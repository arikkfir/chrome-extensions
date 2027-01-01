# chrome-extensions

Small Chrome extensions, written here rather than installed from the Chrome Web Store so that each gets only the access it needs.

| Extension                           | What it does                                                                                         |
| ----------------------------------- | ---------------------------------------------------------------------------------------------------- |
| [Tab Auto-Closer](tab-auto-closer/) | Closes tabs whose address matches your patterns (such as Slack's "open in app" pages) after a delay. |

## Tab Auto-Closer

Opening a Slack link (or a Zoom or Teams one) leaves a tab behind once the desktop app takes over. Tab Auto-Closer closes such tabs a few seconds after they load (3 by default), and shows a banner that counts down and lets you keep the tab open.

Its options page (the toolbar icon, or right-click it and pick **Options**) holds the delay and the list of URL patterns, one per line, as Chrome [match patterns](https://developer.chrome.com/docs/extensions/develop/concepts/match-patterns). A pattern names its scheme, `https://` or `http://`: `*://` is refused. It starts empty, and a line starting with `#` is a comment. The page offers Slack's hand-off pages as examples, which leave Slack's web client (`app.slack.com/client`) alone:

```text
https://*.slack.com/archives/*
https://*.slack.com/app_redirect*
https://*.slack.com/ssb/redirect*
```

Other services' hand-off pages, to add if you use them:

```text
https://*.zoom.us/j/*
https://teams.microsoft.com/l/*
```

The extension installs with no access to any site. **Save** on the options page asks Chrome for access to the sites the patterns name, and gives up access to sites no pattern needs anymore; the **Sites** list shows which have it. Until you save once after installing, no tab gets closed. Settings sync with your Chrome profile.

Chrome asks "Open Slack?" the first time a page hands a link to the app. Tick **Always allow** in that prompt, or the tab may close before you answer it.

Design: [Tab Auto-Closer](docs/chrome-extensions/designs/tab-auto-closer.mdx).

## Install from this repository

1. Clone this repository: `git clone git@git.cobranch.app:kfirs/chrome-extensions.git`.
2. Open `chrome://extensions` and turn on **Developer mode** (top right).
3. Click **Load unpacked** and pick the extension's directory, e.g. `tab-auto-closer/`.
4. On the options page that opens, click **Save** and allow access to the sites listed.

After pulling changes, click the extension's reload button on `chrome://extensions`. An unpacked extension stays on the machine it was loaded on: repeat these steps in every browser.

## Publish to the Chrome Web Store

Publishing lets every Chrome you sign in to install and update the extension, with no developer mode. Job `publish` of `cobranch.yaml` does it on every merge into `main` ([design](docs/chrome-extensions/designs/web-store-publishing.mdx)).

- **To release an extension**, raise `version` in its `manifest.json`. Once the branch merges, the job uploads the extension and submits it for review, and the store publishes it when the review passes. A merge that raises no version publishes nothing.
- **To add an extension**, create its item by hand, since the store's API can't: run `make package`, upload `dist/<extension>.zip` as a new item in the [developer dashboard](https://chrome.google.com/webstore/devconsole), fill in its listing, privacy practices and visibility, and submit it. Then add its directory and item ID to `web-store.json`, and its directory to `EXTENSIONS` in the `Makefile`.

## Develop

`make test` runs the unit tests (Node.js 22 or later), and `npm ci && npm run format` formats everything with Prettier. Job `ci/check` of `cobranch.yaml` runs both checks on every push to a branch, and `main` takes a branch only once it passed.

## License

Copyright © 2026 [Arik Kfir](https://arikkfir.dev) ([KFIRS](https://kfirs.com)), licensed under the [GNU Affero General Public License, version 3](LICENSE). Whoever passes this on, or a work based on it, keeps the author's attribution in [`NOTICE`](NOTICE).
