const work = document.querySelector(".work");
const pin = work.querySelector(".work-pin");
const viewport = work.querySelector(".work-viewport");
const track = work.querySelector(".work-track");
const projects = Array.from(track.querySelectorAll(".project"));
const controls = work.querySelector(".work-controls");
const current = controls.querySelector(".work-current");
const indicator = controls.querySelector(".work-progress span");
const previous = controls.querySelector(".work-previous");
const next = controls.querySelector(".work-next");
const motion = window.matchMedia("(prefers-reduced-motion: no-preference) and (min-height: 620px)");
const firstHold = 0.05;
const lastHold = 0.95;
let activeIndex = -1;
let pendingFrame = null;
let lastProgress = -1;
let lastWidth = 0;

function projectCenter(project) {
  return project.offsetLeft + project.offsetWidth / 2;
}

function renderReel() {
  pendingFrame = null;
  if (!motion.matches) return;

  // Measure the untransformed track so offsets stay stable while the reel moves.
  const bounds = work.getBoundingClientRect();
  const scrollSpan = bounds.height - pin.offsetHeight;
  const width = viewport.clientWidth;
  const scrollProgress = -bounds.top / scrollSpan;
  const progress = Math.max(0, Math.min(1, (scrollProgress - firstHold) / (lastHold - firstHold)));
  if (progress === lastProgress && width === lastWidth) return;
  lastProgress = progress;
  lastWidth = width;

  const centers = projects.map(projectCenter);
  const first = centers[0];
  const last = centers[centers.length - 1];
  const focus = first + (last - first) * progress;
  const offsets = centers.map((center) => center - focus);
  const distances = offsets.map(Math.abs);
  const nearest = distances.indexOf(Math.min(...distances));

  track.style.transform = `translate3d(${width / 2 - focus}px, 0, 0)`;
  projects.forEach((project, index) => {
    const offCenter = Math.min(1, distances[index] / width);
    const drift = Math.max(-12, Math.min(12, -offsets[index] * 0.028));
    project.style.opacity = String(1 - offCenter * 0.42);
    project.style.transform = `scale(${1 - offCenter * 0.05})`;
    project.querySelector("img").style.transform = `translate3d(${drift}px, 0, 0) scale(1.08)`;
  });
  indicator.style.transform = `scaleX(${progress})`;

  if (nearest !== activeIndex) {
    activeIndex = nearest;
    current.textContent = String(nearest + 1).padStart(2, "0");
    previous.setAttribute("aria-disabled", String(nearest === 0));
    next.setAttribute("aria-disabled", String(nearest === projects.length - 1));
  }
}

function scheduleReel() {
  if (pendingFrame === null && motion.matches) pendingFrame = requestAnimationFrame(renderReel);
}

function updateMotion() {
  work.classList.toggle("has-reel", motion.matches);
  controls.hidden = !motion.matches;
  lastProgress = -1;

  if (!motion.matches) {
    track.style.removeProperty("transform");
    projects.forEach((project) => {
      project.style.removeProperty("transform");
      project.style.removeProperty("opacity");
      project.querySelector("img").style.removeProperty("transform");
    });
  }
  scheduleReel();
}

function scrollToProject(index, behavior) {
  if (!motion.matches || index < 0 || index >= projects.length) return;
  const first = projectCenter(projects[0]);
  const last = projectCenter(projects[projects.length - 1]);
  const progress = (projectCenter(projects[index]) - first) / (last - first);
  const stop = firstHold + progress * (lastHold - firstHold);
  const bounds = work.getBoundingClientRect();
  const top = window.scrollY + bounds.top + stop * (bounds.height - pin.offsetHeight);
  window.scrollTo({ top, behavior });
}

previous.addEventListener("click", () => scrollToProject(activeIndex - 1, "smooth"));
next.addEventListener("click", () => scrollToProject(activeIndex + 1, "smooth"));
window.addEventListener("scroll", scheduleReel, { passive: true });
window.addEventListener("resize", () => {
  lastProgress = -1;
  scheduleReel();
});
motion.addEventListener("change", updateMotion);
updateMotion();

const menu = document.querySelector(".mobile-nav");
menu.addEventListener("click", (event) => {
  if (event.target.closest("a")) menu.open = false;
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && menu.open) {
    menu.open = false;
    menu.querySelector("summary").focus();
  }
});

const dialog = document.querySelector(".case-dialog");
const dialogTitle = dialog.querySelector("#case-title");
const dialogCategory = dialog.querySelector(".case-category");
const dialogMedia = dialog.querySelector(".case-media");
const dialogDescription = dialog.querySelector(".case-description");

projects.forEach((project, index) => {
  const open = project.querySelector(".project-open");
  open.hidden = false;

  open.addEventListener("focus", () => {
    const bounds = open.getBoundingClientRect();
    const view = viewport.getBoundingClientRect();
    if (bounds.left < view.left || bounds.right > view.right) scrollToProject(index, "instant");
  });

  open.addEventListener("click", () => {
    const caseContent = document.getElementById(open.dataset.project);
    const image = project.querySelector("img").cloneNode();
    image.className = "case-image";
    image.loading = "eager";
    image.removeAttribute("style");
    dialogCategory.textContent = project.querySelector(".project-type").textContent;
    dialogTitle.textContent = project.querySelector(".project-title").textContent;
    dialogMedia.replaceChildren(image);
    dialogDescription.replaceChildren(caseContent.content.cloneNode(true));
    dialog.showModal();
    dialog.scrollTop = 0;
  });
});

dialog.addEventListener("click", (event) => {
  if (event.target === dialog) dialog.close();
});
