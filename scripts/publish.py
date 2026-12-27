"""Publishes to the Chrome Web Store each extension of web-store.json whose manifest version is above the store's.

Job publish of cobranch.yaml runs it on main, signed in by Cobranch as the store's service account.
"""

import io
import json
import os
import pathlib
import sys
import time
import urllib.parse
import urllib.request
import zipfile

STORE_URL = "https://chromewebstore.googleapis.com"
STORE_SCOPE = "https://www.googleapis.com/auth/chromewebstore"
UPLOAD_POLL_INTERVAL_SECONDS = 5
UPLOAD_POLL_COUNT = 24


def call(url, token=None, data=None, content_type="application/json", method=None):
    headers = {"Content-Type": content_type}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as err:
        raise RuntimeError(f"{request.get_method()} {url} answered {err.code}: {err.read().decode()}") from err


def store_token():
    """Trades the run's ID token for an access token of the service account, for the store's scope alone."""
    credentials = json.loads(pathlib.Path(os.environ["GOOGLE_APPLICATION_CREDENTIALS"]).read_text())
    federated = call(
        credentials["token_url"],
        data=urllib.parse.urlencode(
            {
                "grant_type": "urn:ietf:params:oauth:grant-type:token-exchange",
                "audience": credentials["audience"],
                "scope": "https://www.googleapis.com/auth/cloud-platform",
                "requested_token_type": "urn:ietf:params:oauth:token-type:access_token",
                "subject_token": pathlib.Path(credentials["credential_source"]["file"]).read_text().strip(),
                "subject_token_type": credentials["subject_token_type"],
            }
        ).encode(),
        content_type="application/x-www-form-urlencoded",
    )
    impersonated = call(
        credentials["service_account_impersonation_url"],
        token=federated["access_token"],
        data=json.dumps({"scope": [STORE_SCOPE]}).encode(),
    )
    return impersonated["accessToken"]


def version_key(version):
    # Chrome reads a version as four numbers, so 1.0 and 1.0.0.0 are one version.
    parts = [int(part) for part in version.split(".")]
    return parts + [0] * (4 - len(parts))


def store_versions(status):
    revisions = [status.get("publishedItemRevisionStatus"), status.get("submittedItemRevisionStatus")]
    return [
        channel["crxVersion"] for revision in revisions if revision for channel in revision.get("distributionChannels", [])
    ]


def package(directory):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(directory.rglob("*")):
            relative = path.relative_to(directory)
            if path.is_file() and not any(part.startswith(".") for part in relative.parts):
                archive.write(path, relative.as_posix())
    return buffer.getvalue()


def publish(token, publisher_id, name, item_id):
    item = f"publishers/{publisher_id}/items/{item_id}"
    version = json.loads(pathlib.Path(name, "manifest.json").read_text())["version"]
    versions = store_versions(call(f"{STORE_URL}/v2/{item}:fetchStatus", token))
    if any(version_key(version) <= version_key(other) for other in versions):
        print(f"{name}: {version} is not above the store's {', '.join(versions)}; nothing to publish")
        return
    upload = call(
        f"{STORE_URL}/upload/v2/{item}:upload", token, package(pathlib.Path(name)), content_type="application/zip"
    )
    state = upload.get("uploadState")
    for _ in range(UPLOAD_POLL_COUNT):
        if state != "IN_PROGRESS":
            break
        time.sleep(UPLOAD_POLL_INTERVAL_SECONDS)
        state = call(f"{STORE_URL}/v2/{item}:fetchStatus", token).get("lastAsyncUploadState")
    if state != "SUCCEEDED":
        raise RuntimeError(f"upload of {name} {version} ended as {state}: {json.dumps(upload)}")
    published = call(f"{STORE_URL}/v2/{item}:publish", token, data=b"{}")
    print(f"{name}: uploaded {version}; the store answers {json.dumps(published)}")


def main():
    settings = json.loads(pathlib.Path("web-store.json").read_text())
    token = store_token()
    failed_count = 0
    for name, item_id in settings["itemIDs"].items():
        try:
            publish(token, settings["publisherID"], name, item_id)
        except Exception as err:  # one extension's failure must not hide the others'
            failed_count += 1
            print(f"{name}: {err}", file=sys.stderr)
    sys.exit(1 if failed_count else 0)


if __name__ == "__main__":
    main()
