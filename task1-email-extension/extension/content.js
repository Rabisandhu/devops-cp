/* ------------------------------------------------------------------
   Gmail AI Reply Assistant - content script
   Runs inside mail.google.com. Detects when an email thread is opened,
   extracts its text, sends it to the backend and renders the suggestion.
-------------------------------------------------------------------*/

const API_BASE = "https://gmail-ai-reply-xkcu.onrender.com";   // <-- change after deploying

let lastEmailFingerprint = null;

/* Gmail renders the message body inside a div with class "a3s".
   The subject line sits in an h2 with class "hP".
   These class names are stable enough for an assignment-level scraper. */
function extractOpenEmail() {
  const subjectEl = document.querySelector("h2.hP");
  const bodyEls = document.querySelectorAll("div.a3s");

  if (!subjectEl || bodyEls.length === 0) return null;

  // Last .a3s block = the most recent message in the thread
  const bodyEl = bodyEls[bodyEls.length - 1];

  const senderEl = document.querySelector("span.gD");
  const sender = senderEl ? (senderEl.getAttribute("email") || senderEl.innerText) : "unknown";

  const subject = subjectEl.innerText.trim();
  const body = bodyEl.innerText.trim();

  if (!body) return null;

  return { sender, subject, body };
}

function fingerprint(email) {
  return email.subject + "||" + email.body.slice(0, 200);
}

/* ---------------- UI panel ---------------- */

function ensurePanel() {
  let panel = document.getElementById("ai-reply-panel");
  if (panel) return panel;

  panel = document.createElement("div");
  panel.id = "ai-reply-panel";
  panel.innerHTML = `
    <div class="airp-header">
      <span>AI Suggested Reply</span>
      <button id="airp-close" title="Close">&times;</button>
    </div>
    <div class="airp-meta" id="airp-meta"></div>
    <div class="airp-body" id="airp-body">Waiting for an email...</div>
    <div class="airp-actions">
      <button id="airp-copy">Copy</button>
      <button id="airp-regen">Regenerate</button>
    </div>
  `;
  document.body.appendChild(panel);

  panel.querySelector("#airp-close").onclick = () => panel.remove();
  panel.querySelector("#airp-copy").onclick = () => {
    const text = document.getElementById("airp-body").innerText;
    navigator.clipboard.writeText(text);
    const btn = document.getElementById("airp-copy");
    btn.innerText = "Copied";
    setTimeout(() => (btn.innerText = "Copy"), 1200);
  };
  panel.querySelector("#airp-regen").onclick = () => {
    lastEmailFingerprint = null;
    checkForEmail();
  };

  return panel;
}

function setPanelState(metaText, bodyText, isLoading) {
  const panel = ensurePanel();
  panel.querySelector("#airp-meta").innerText = metaText || "";
  const body = panel.querySelector("#airp-body");
  body.innerText = bodyText;
  body.classList.toggle("airp-loading", !!isLoading);
}

/* ---------------- Backend call ---------------- */

async function fetchSuggestion(email) {
  setPanelState(`Re: ${email.subject}`, "Generating a reply...", true);

  try {
    const res = await fetch(`${API_BASE}/suggest-reply`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(email)
    });

    if (!res.ok) {
      throw new Error(`Service returned ${res.status}`);
    }

    const data = await res.json();
    setPanelState(`Re: ${email.subject}`, data.suggestion, false);
  } catch (err) {
    setPanelState(
      `Re: ${email.subject}`,
      "Could not reach the reply service.\n\n" + err.message,
      false
    );
  }
}

/* ---------------- Polling loop ---------------- */

function checkForEmail() {
  const email = extractOpenEmail();
  if (!email) return;

  const fp = fingerprint(email);
  if (fp === lastEmailFingerprint) return;   // same email, don't re-ask

  lastEmailFingerprint = fp;
  fetchSuggestion(email);
}

/* Gmail is a single page app, so there is no page load to hook into.
   A MutationObserver on the main container catches thread switches. */
const observer = new MutationObserver(() => {
  clearTimeout(window.__airpTimer);
  window.__airpTimer = setTimeout(checkForEmail, 600);  // debounce
});

observer.observe(document.body, { childList: true, subtree: true });

setTimeout(checkForEmail, 1500);
