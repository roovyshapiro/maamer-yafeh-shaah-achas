// Previews of the sources that link to Sefaria. The text is loaded from Sefaria only when someone
// points at a link with a mouse or reaches it with the keyboard. If it does not load, nothing
// appears and the link still works. On a phone there is no preview: a tap opens the link.
const preview = document.createElement("div");
preview.id = "source-preview";
preview.setAttribute("role", "tooltip");
preview.hidden = true;
document.body.append(preview);

// The English for Tanach. Every other source shows the English that Sefaria shows first.
const TANACH = "The Koren Jerusalem Bible";
const loaded = new Map(); // one request for each source, however often it is pointed at
let current = null;
let timer = 0;

function load(link) {
  const address = new URL(link.href);
  if (!loaded.has(address.pathname)) {
    const versions = `version=hebrew&version=english&version=english|${encodeURIComponent(TANACH)}`;
    const request = fetch(
      `${address.origin}/api/v3/texts${address.pathname}?${versions}&return_format=text_only`,
      { credentials: "omit", referrerPolicy: "no-referrer" },
    ).then((answer) => {
      if (!answer.ok) throw new Error(answer.status);
      return answer.json();
    });
    request.catch(() => loaded.delete(address.pathname)); // try again next time
    loaded.set(address.pathname, request);
  }
  return loaded.get(address.pathname);
}

// Sefaria's text can be a string or lists of strings. Any code in it is dropped.
const plain = (value) => new DOMParser().parseFromString(value, "text/html").body.textContent
  .replace(/\{[פס]\}/g, "").replace(/\s+/g, " ").trim();
const paragraphs = (value) => [value].flat(Infinity).filter(Boolean).map(plain).filter(Boolean);

// Hebrew words without nekudos, punctuation or vov and yud, so that different spellings match.
const FINALS = { ך: "כ", ם: "מ", ן: "נ", ף: "פ", ץ: "צ" };
function bare(word) {
  const letters = word.replace(/[^א-ת]/g, "").replace(/[ךםןףץ]/g, (letter) => FINALS[letter]);
  return letters.slice(0, 1) + letters.slice(1).replace(/[וי]/g, "");
}

// The longest run of words that the source shares with the words quoted on our page.
function sharedRun(words, quoted) {
  let best = { start: 0, length: 0 };
  let before = [];
  words.forEach((word, i) => {
    const row = quoted.map((other, j) => (word && word === other ? (before[j - 1] || 0) + 1 : 0));
    const length = Math.max(0, ...row);
    if (length > best.length) best = { start: i - length + 1, length };
    before = row;
  });
  return best;
}

function hebrewBlock(lines, link) {
  const block = document.createElement("div");
  block.className = "he";
  block.lang = "he";
  block.dir = "rtl";
  const pieces = lines.join("\n").split(/([\s־]+)/); // words, with what separates them in between
  const words = pieces.filter((_, i) => i % 2 === 0).map(bare);
  const quote = link.closest(".box, .pair").querySelector(".he").textContent;
  const run = sharedRun(words, quote.split(/[\s־]+/).map(bare).filter(Boolean));
  if (run.length < 2) {
    block.textContent = pieces.join("");
    return block;
  }
  const [from, to] = [run.start * 2, (run.start + run.length) * 2 - 1];
  const mark = document.createElement("mark");
  mark.textContent = pieces.slice(from, to).join("");
  block.append(pieces.slice(0, from).join(""), mark, pieces.slice(to).join(""));
  return block;
}

function fill(link, source) {
  const hebrew = source.versions.find((version) => version.language === "he");
  const translations = source.versions.filter((version) => version.language === "en");
  const english = translations.find((version) => version.versionTitle === TANACH)
    || translations.find((version) => !version.versionTitle.includes("Gender-Sensitive"));
  const lines = paragraphs(hebrew && hebrew.text);
  if (!lines.length) return false;
  const translation = paragraphs(english && english.text);

  const title = document.createElement("p");
  title.className = "preview-title";
  title.textContent = source.ref;
  preview.replaceChildren(title, hebrewBlock(lines, link));
  if (translation.length) {
    const block = document.createElement("div");
    block.className = "preview-en";
    block.textContent = translation.join("\n");
    preview.append(block);
  }
  const credit = document.createElement("p");
  credit.className = "small";
  credit.textContent = `From Sefaria${translation.length ? `. English: ${english.versionTitle}` : ""}`;
  preview.append(credit);
  return true;
}

// Above the reference of a quoted box and below a source line, so the words we quote stay in view.
function place(link) {
  const spot = link.getBoundingClientRect();
  const { offsetWidth: width, offsetHeight: height } = preview;
  const above = spot.top - height - 8;
  const below = spot.bottom + 8;
  const fitsBelow = below + height <= innerHeight;
  const goAbove = link.closest(".reference") ? above >= 0 || !fitsBelow : !fitsBelow && above >= 0;
  const left = Math.max(8, Math.min(spot.left, document.documentElement.clientWidth - width - 8));
  preview.style.left = `${left + scrollX}px`;
  preview.style.top = `${(goAbove ? above : below) + scrollY}px`;
}

async function show(link) {
  let source;
  try {
    source = await load(link);
  } catch {
    return;
  }
  if (link !== current || !fill(link, source)) return; // the visitor has moved on
  preview.hidden = false;
  place(link);
  const mark = preview.querySelector("mark");
  if (mark) mark.parentElement.scrollTop = mark.offsetTop - mark.parentElement.offsetTop - 30;
  link.setAttribute("aria-describedby", preview.id);
}

function close() {
  clearTimeout(timer);
  if (current) current.removeAttribute("aria-describedby");
  current = null;
  preview.hidden = true;
}

function open(link, wait) {
  if (link === current) {
    clearTimeout(timer);
    return;
  }
  close();
  current = link;
  timer = setTimeout(show, wait, link);
}

function closeSoon() { // time to move the mouse from the link into the preview
  clearTimeout(timer);
  timer = setTimeout(close, 250);
}

for (const link of document.querySelectorAll("a.sefaria")) {
  link.addEventListener("pointerenter", (event) => {
    if (event.pointerType === "mouse") open(link, 250); // not when the mouse only passes over
  });
  link.addEventListener("pointerleave", closeSoon);
  link.addEventListener("focus", () => {
    if (link.matches(":focus-visible")) open(link, 0);
  });
  link.addEventListener("blur", close);
}
preview.addEventListener("pointerenter", () => clearTimeout(timer));
preview.addEventListener("pointerleave", closeSoon);
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") close();
});
