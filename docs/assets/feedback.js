// The feedback button. Pressing Send passes the note to the form service, which emails it to the
// owner. Nothing is sent before that. Without JavaScript the button is an email link.
const report = document.getElementById("report-button");
const dialog = document.getElementById("report");
const form = dialog.querySelector("form");
const note = document.getElementById("report-note");
const shown = document.getElementById("report-details");
const status = document.getElementById("report-status");
const reply = document.getElementById("report-reply");
const sendButton = document.getElementById("report-send");
const { email, service } = dialog.dataset;
const pageName = document.title.split(" | ")[0];
let selected = "";
let details = "";

// The numbered passage (or class, on the maamar page) that the visitor is looking at.
function currentSection(selection) {
  const node = selected && selection.anchorNode;
  const element = node && (node.nodeType === Node.ELEMENT_NODE ? node : node.parentElement);
  const chosen = element && element.closest("main section[id]");
  if (chosen) return chosen.id;
  const above = [...document.querySelectorAll("main section[id]")]
    .filter((section) => section.getBoundingClientRect().top < innerHeight / 2);
  return above.length ? above.at(-1).id : "";
}

function collect() {
  const selection = getSelection();
  const section = currentSection(selection);
  const lines = [
    `Page: ${pageName}`,
    `Link: ${location.href.split("#")[0]}${section && `#${section}`}`,
  ];
  if (selected) lines.push(`Selected text: ${selected}`);
  lines.push(`Browser: ${navigator.userAgent}`, `Window: ${innerWidth} x ${innerHeight}`);
  return lines.join("\n");
}

// Pressing the button can clear the selection, so read it first.
function readSelection() {
  const value = getSelection().toString().replace(/\s+/g, " ").trim();
  selected = value.length > 120 ? `${value.slice(0, 120)}...` : value;
}
report.addEventListener("pointerdown", readSelection);

report.setAttribute("role", "button");
report.setAttribute("aria-haspopup", "dialog");
report.addEventListener("click", (event) => {
  event.preventDefault();
  if (event.detail === 0) readSelection(); // opened with the keyboard
  details = collect();
  shown.textContent = details;
  status.textContent = "";
  dialog.showModal();
  note.focus();
});

const message = () => `${note.value.trim()}\n\n---\n${details}`;

function say(text) {
  status.textContent = text;
  status.scrollIntoView({ block: "nearest" }); // on a phone it can be below the edge of the popup
}

// Only for when the note cannot be sent from the page. Email apps refuse very long links.
function showEmailLink(text) {
  say(`${text} `);
  const link = document.createElement("a");
  const body = encodeURIComponent(message().replace(/\n/g, "\r\n"));
  link.href = `${report.href}${body.length < 1700 ? `&body=${body}` : ""}`;
  link.textContent = `Email it to ${email}`;
  status.append(link);
  status.scrollIntoView({ block: "nearest" });
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!service) return showEmailLink("Sending from the page is not set up yet.");
  sendButton.disabled = true;
  say("Sending...");
  try {
    const response = await fetch(service, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({
        _subject: `Website feedback: ${pageName}`,
        ...(reply.value.trim() && { email: reply.value.trim() }),
        message: message(),
      }),
    });
    if (!response.ok) throw new Error(response.status);
    note.value = "";
    say("Thank you. Your note was sent.");
  } catch {
    showEmailLink("Sorry, your note could not be sent. It is still here, so you can try again.");
  } finally {
    sendButton.disabled = false;
  }
});
document.getElementById("report-close").addEventListener("click", () => dialog.close());
