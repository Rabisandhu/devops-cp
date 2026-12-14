# Task 1 — Gmail AI Reply Assistant (Chrome Extension + Remote Service)

## What it does
1. A content script runs on `mail.google.com` and detects when an email thread is opened.
2. It extracts the sender, subject and body from the Gmail DOM.
3. It POSTs that text to a remotely hosted FastAPI service.
4. The service calls an LLM and returns a suggested reply.
5. The reply is shown to the user in a floating panel with Copy / Regenerate buttons.

```
Gmail page ──► content.js ──HTTP──► FastAPI service ──► LLM API
    ▲                                                     │
    └──────────── suggested reply panel ◄─────────────────┘
```

## Part A — Run the backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux
pip install -r requirements.txt

set GROQ_API_KEY=your_key_here   # Windows
# export GROQ_API_KEY=your_key_here

uvicorn main:app --reload --port 8000
```

Get a free key at https://console.groq.com (no credit card, generous free tier).

Check it works: open http://localhost:8000/docs and try `POST /suggest-reply` with
```json
{ "sender": "ali@example.com", "subject": "Project update", "body": "Can you send the report by Friday?" }
```

## Part B — Load the extension

1. Open `chrome://extensions`
2. Turn on **Developer mode** (top right)
3. Click **Load unpacked** and select the `extension/` folder
4. Open Gmail and click any email — the panel appears at the bottom right

## Part C — Deploy the service remotely

The requirement says *"hosted remotely"*, so the service must not stay on localhost.

**Render (free):**
1. Push this repo to GitHub
2. render.com → New → Web Service → connect the repo, root directory `backend`
3. Build: `pip install -r requirements.txt`
4. Start: `uvicorn main:app --host 0.0.0.0 --port $PORT`
5. Add environment variable `GROQ_API_KEY`
6. Copy the deployed URL

Then update two places in the extension:
- `extension/content.js` → `const API_BASE = "https://your-app.onrender.com";`
- `extension/manifest.json` → `host_permissions` already includes `https://*.onrender.com/*`

Reload the extension in `chrome://extensions`.

A `Dockerfile` is included if you prefer to deploy a container instead.

## Notes
- CORS middleware is required because the request originates from `mail.google.com`.
- Email body is truncated to 4000 characters to keep token usage predictable.
- A MutationObserver (debounced 600 ms) is used instead of a page-load event, because Gmail is a single page app and never reloads.
- Gmail's class names (`h2.hP`, `div.a3s`, `span.gD`) are obfuscated but stable; if Google changes them the selectors in `content.js` need updating.

## Files
```
extension/
  manifest.json   Manifest V3 config
  content.js      DOM extraction, API call, panel rendering
  panel.css       Panel styling
  popup.html      Toolbar popup
backend/
  main.py         FastAPI service
  requirements.txt
  Dockerfile
  .env.example
```
