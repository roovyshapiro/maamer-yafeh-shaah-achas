// "Watch here" and "Listen here". Nothing is loaded from YouTube or Spotify until one is pressed.
let openButton = null;

function closePlayer() {
  openButton.textContent = openButton.dataset.label;
  openButton.setAttribute("aria-expanded", "false");
  openButton.closest(".recording").querySelector(".player").remove();
  openButton = null;
}

function openPlayer(button) {
  const frame = document.createElement("iframe");
  frame.src = button.dataset.player;
  frame.title = button.dataset.title;
  frame.className = button.dataset.kind;
  frame.allow = "autoplay; encrypted-media; fullscreen; picture-in-picture";
  frame.referrerPolicy = "strict-origin-when-cross-origin"; // YouTube will not play without it

  const box = document.createElement("div");
  box.className = "player";
  box.append(frame);
  button.closest(".recording").append(box);

  button.dataset.label = button.textContent;
  button.textContent = "Close player";
  button.setAttribute("aria-expanded", "true");
  openButton = button;
}

for (const button of document.querySelectorAll(".play")) {
  button.addEventListener("click", () => {
    const wasOpen = button === openButton;
    if (openButton) closePlayer(); // one player at a time
    if (!wasOpen) openPlayer(button);
  });
}
