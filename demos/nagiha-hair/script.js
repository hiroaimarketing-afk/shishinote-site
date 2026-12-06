const menu = document.querySelector(".mobile-menu");
menu.addEventListener("click", (event) => {
  if (event.target.closest("a")) menu.open = false;
});
menu.addEventListener("keydown", (event) => {
  if (event.key !== "Escape" || !menu.open) return;
  menu.open = false;
  menu.querySelector("summary").focus();
});

const reservation = document.querySelector(".reservation");
const form = reservation.querySelector("form");
const service = form.elements.namedItem("service");
const result = form.querySelector(".result");
let returnToMenu = false;

if (typeof reservation.showModal === "function") {
  document.querySelectorAll("[data-reserve]").forEach((link) => {
    link.addEventListener("click", (event) => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      returnToMenu = menu.contains(link);
      form.reset();
      result.textContent = "";
      reservation.showModal();
    });
  });
}

reservation.querySelector(".close").addEventListener("click", () => reservation.close());
reservation.addEventListener("close", () => {
  if (returnToMenu) menu.querySelector("summary").focus();
});
reservation.addEventListener("click", (event) => {
  if (event.target === reservation) reservation.close();
});
service.addEventListener("change", () => {
  result.textContent = "";
});
form.addEventListener("submit", (event) => {
  event.preventDefault();
  result.textContent = `「${service.value}」を選択しました。予約内容は送信されていません。`;
});
