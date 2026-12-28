# Headache Log

A small home-screen web app for logging headaches, painkillers and a short bedtime check. Works offline.
This repository holds only the app. Entries and the medicine list stay on the phone and are never stored here.

| File | What it does |
|---|---|
| `index.html`, `styles.css`, `app.js` | The screens |
| `store.js` | Saves entries on the phone; export and restore |
| `model.js` | Turns entries into headaches, doses and days |
| `sw.js` | Keeps the app available offline |
| `room.js`, `one/` | One home-screen icon shared with the training tracker (`../training-tracker/`) |
| `FORMAT.md` | How the data is stored |
| `tests/` | `python tests/test_app.py` runs the whole app in a browser (needs playwright); `test_room.py` tests the shared icon |

## Updating
1. Raise the version in **both** `store.js` (`APP`) and `sw.js` (`VERSION`), and add to `CHANGELOG.md`.
2. Upload the changed files to `main` (Add file > Upload files). GitHub Pages publishes them in a minute or two.
3. The phone downloads the update when the app is opened with a connection, and uses it the next time it's opened.

**Undo a bad update:** open the commit on GitHub, choose Revert, then raise the version again so phones pick it up.

## Good to know
- Always open it from the home-screen icon. Safari may keep a separate copy of the data.
- Other apps share this web address. This one only touches its own database (`headache-log`) and its own offline copy (`headache-log-…`).
- Changing the web address, the repository name or the phone leaves the data behind: export first, then restore.
- It's a record, not medical advice.
