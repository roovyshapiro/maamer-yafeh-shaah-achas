// Opens and closes the menu on small screens. Without JavaScript the menu simply stays open.
const button = document.getElementById("menu-button");
const menu = document.getElementById("menu");
document.documentElement.classList.add("js");

function setMenu(open) {
  button.setAttribute("aria-expanded", String(open));
  menu.classList.toggle("open", open);
}

button.addEventListener("click", () => setMenu(button.getAttribute("aria-expanded") !== "true"));
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && button.getAttribute("aria-expanded") === "true") {
    setMenu(false);
    button.focus();
  }
});

// On wide screens the menu scrolls by itself, so bring the current page into view.
const current = menu.querySelector("[aria-current]");
if (current && menu.scrollHeight > menu.clientHeight) {
  menu.scrollTop = current.offsetTop - menu.clientHeight / 3;
}
