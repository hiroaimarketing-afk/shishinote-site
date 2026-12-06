const menu = document.querySelector(".mobile-nav");
menu.addEventListener("click", (event) => {
  if (event.target.closest("a")) menu.open = false;
});
menu.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && menu.open) {
    menu.open = false;
    menu.querySelector("summary").focus();
  }
});

const reservation = document.querySelector(".reservation");
const form = reservation.querySelector("form");
const result = reservation.querySelector(".reservation-result");

document.querySelectorAll("[data-reserve]").forEach((trigger) => {
  trigger.addEventListener("click", (event) => {
    if (!reservation.showModal || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    form.reset();
    result.hidden = true;
    reservation.showModal();
    reservation.scrollTop = 0;
  });
});

reservation.querySelector(".close").addEventListener("click", () => reservation.close());
reservation.addEventListener("click", (event) => {
  if (event.target === reservation) reservation.close();
});
form.addEventListener("change", () => { result.hidden = true; });
form.addEventListener("submit", (event) => {
  event.preventDefault();
  const selection = new FormData(form);
  result.hidden = false;
  result.textContent = `${selection.get("visit")} ／ ${selection.get("slot")}を選択しました。予約は送信されていません。`;
});

const route = document.querySelector("[data-route]");
const markers = route.querySelectorAll(".step-number");
const firstMarker = markers[0];
const lastMarker = markers[markers.length - 1];
const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
let frame = null;

function drawRoute() {
  frame = null;
  const routeBox = route.getBoundingClientRect();
  const firstBox = firstMarker.getBoundingClientRect();
  const lastBox = lastMarker.getBoundingClientRect();
  const start = firstBox.top + firstBox.height / 2;
  const end = lastBox.top + lastBox.height / 2;
  const span = Math.max(1, end - start);
  const progress = reduced.matches ? 1 : Math.max(0, Math.min(1, (window.innerHeight * 0.65 - start) / span));
  route.style.setProperty("--route-end", `${routeBox.bottom - end}px`);
  route.style.setProperty("--route-progress", String(progress));
}

function scheduleRoute() {
  if (frame === null) frame = requestAnimationFrame(drawRoute);
}

window.addEventListener("scroll", scheduleRoute, { passive: true });
window.addEventListener("resize", scheduleRoute);
reduced.addEventListener("change", scheduleRoute);
new ResizeObserver(scheduleRoute).observe(route);
drawRoute();
