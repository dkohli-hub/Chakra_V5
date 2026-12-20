# html-frontend-v24

DK's current prototype (V44; the folder keeps its V24 name so the Render site is unchanged), served as its own static site. It uses the same backend
and the same database as `html-frontend` (V22), which stays as it is.

- `index.html` — DK's prototype (now V44, from Chakra_v44_Prototype_112926_v1.html), unchanged (it already has
  `var USER_ACCOUNTS = [];` and `<script src="chakra-api.js"></script>`).
- `chakra-api.js` — a copy of the V22 adapter with two V24 additions:
  - after tasks load it calls `remInit()`, which starts the reminders bell and Location AI mode;
  - `locAiCall` (Location AI matching) goes to the backend's `/llm/parse`.

V36 changes (adapter + backend):
- No password on V36's home page. The adapter asks for the password once per phone and keeps
  the 30-day sign-in on that phone, so Enter just works after that. A refused sign-in is forgotten.
- The home page's AI light asks the backend (`/llm/parse`), not the page's `/api/ai`.
- Five new task fields are stored: `links`, `wa_msg`, `snooze_until`, `ignore_until`, `schedule`
  (columns added by `chakra-mcp/add_v36_columns.py`).
- The scheduler server V36 can call (`/schedule`, `/cancel`, `/status`) is not built yet; until an
  address is set in Config, scheduled tasks show "waiting for scheduler link".
V38 changes (adapter + backend):
- Six more task fields are stored: `bucket_reason`, `bucket_by`, `bucket_at` (why, by whom and when
  Chakra filed a task's bucket), `date_reason` (why Chakra moved a date), `source_url` (where the
  task came from) and `task_code` (its task ID). The backend adds these columns itself at startup
  (`backend/app/database.py`, add-only, `IF NOT EXISTS`).
- Everything else new in V37/V38 (birthdays from Google Contacts, calendar) talks to Google directly.

V43: Super Tasks (group tasks under one ST_ code and one date window). No backend change: the code is kept in the task details note
("Super Task ID: ST_XXX"), which is already stored; the separate superTaskId field is not sent to the server.


V44: Super Tasks get a short name (up to 20 characters), can be renamed, have a task taken out or be dissolved,
and the tree can be sent by Text, Email or WhatsApp; pop-ups now open in the centre of the screen. No backend change:
the name is kept in the details note ("Super Task Name: ..."); the superTaskName field is not sent to the server.

V42: finds a person's name in the task title by itself. Three more fields, added at startup:
`contact_auto` (name picked automatically), `contact_manual` (DK set or cleared it, so it is not
re-guessed) and `contact_tried` (already looked, so it does not look again after a reload).

V41 (includes V40): six more task fields are stored, again added by the backend at startup:
`contact_name` (the person a task is about), `contact_card` and `contact_card_for` (their Google
contact card and the name it was looked up for), `contact_state` (lookup status; "looking" is not
saved), `pin` (location pin) and `pin_ask` (DK's yes/no to pinning).

V39: remembers the Google sign-in on the phone until it expires; no backend change.

Tasks are shared with the V22 site: a change in one shows in the other after a reload.

## Reminders and location settings

These, including DK's Google Maps key, are kept only in the browser
(Utilities → Reminders & location), never in git or the backend. The key needs
the Places API (New) and Geocoding API enabled, and is best restricted to this
site's URL. Location needs HTTPS, which Render provides.

## Render

Static site: root directory `html-frontend-v24`, no build command, publish directory `.`.

## Testing locally

Serve this folder (`python -m http.server 8767`) and open
`http://localhost:8767/?api=http://localhost:8000` to point it at a local backend.

2026-12-19: address lookup on the server + phone alerts (adapter + backend; index.html untouched)
- `chakra-api.js` now sends the page's Google Geocoding and Places (New) calls to the backend
  (`/geo/geocode`, `/geo/places-nearby`), which holds the key. Needs env `GOOGLE_MAPS_API_KEY` on the API
  service (optional `GEO_DAILY_CAP`, default 1000). The page's "Google Maps key" box is no longer needed;
  the adapter fills a placeholder so the page does not ask for one.
- Phone alerts (web push, works on a locked phone): `sw.js`, `manifest.json`, `icon-180.png`, `chakra-push.js`
  (loaded by chakra-api.js; adds "Phone alerts" and "Test address lookup" buttons at the bottom of Utilities).
  Backend: `app/push.py` (checks every 30 s; a task with a due time alerts when the time arrives, plus one
  "Today" summary from 8 AM Chicago time; Karya + open only, skips snoozed/ignored; shows the short title),
  `app/routers/push.py`, new tables `push_config`, `push_subscriptions`, `push_sent` (created at startup).
  Signing keys are made on first start and kept in `push_config`. Needs pywebpush (requirements.txt).
- iPhone: alerts only work from the Home Screen icon (Share, Add to Home Screen), after the manifest exists.
- Cannot do: place-based reminders while the phone is locked (a web page cannot track location in the background).

2026-12-19 (re-save, still V44): the build chat applied Chakra_Server_Update_121926_ver1.md: one code comment, and the obsolete "Google Maps key" box/messages now say address lookup is handled by Chakra's server. Same version number; adapter contract checked (see the note's section 3).
