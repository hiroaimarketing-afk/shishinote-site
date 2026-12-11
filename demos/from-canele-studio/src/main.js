// =========================================================
// 1. Pulse Loading Overlay Hide (after 850ms)
// =========================================================
const loadingArea = document.getElementById('loading-area');
window.addEventListener('DOMContentLoaded', () => {
  setTimeout(() => {
    if (loadingArea) loadingArea.classList.add('hide');
  }, 850);
});

// =========================================================
// 2. Oval Hero Crossfade Slider
// =========================================================
const heroSlides = Array.from(document.querySelectorAll('.hero_slide'));
let slideIdx = 0;
if (heroSlides.length > 1) {
  setInterval(() => {
    heroSlides[slideIdx].classList.remove('is-active');
    slideIdx = (slideIdx + 1) % heroSlides.length;
    heroSlides[slideIdx].classList.add('is-active');
  }, 4400);
}

// =========================================================
// 3. Scroll-Linked Hero Fade-Out, Floating Bird Fade & Logo Shrink
// =========================================================
const heroFadeTarget = document.getElementById('hero-fade-target');
const floatingBird = document.getElementById('floating-bird');
const mainLogo = document.getElementById('main-logo');
const heroNews = document.getElementById('hero-news');

function handleScroll() {
  const y = window.scrollY;
  const vh = Math.max(1, window.innerHeight);
  const ratio = y / vh;

  if (heroFadeTarget) {
    heroFadeTarget.style.opacity = String(Math.max(0, 1 - ratio * 1.45));
  }
  if (floatingBird) {
    floatingBird.style.opacity = String(Math.max(0, 1 - ratio * 1.9));
  }
  if (mainLogo) {
    mainLogo.classList.toggle('scrolllogo', y > 680);
  }
  if (heroNews) {
    heroNews.classList.toggle('scrolldisplaynone', y > 180);
  }
}

window.addEventListener('scroll', handleScroll, { passive: true });
handleScroll();

// =========================================================
// 4. 3-Speed Scroll Reveal Observer
// =========================================================
const revealObs = new IntersectionObserver(
  (entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add('is-in');
        revealObs.unobserve(entry.target);
      }
    });
  },
  { threshold: 0.08, rootMargin: '0px 0px -30px 0px' }
);

document
  .querySelectorAll('.effect_fadeinup, .effect_fadeinup_late, .effect_fadeinup_late_2')
  .forEach((el) => revealObs.observe(el));

// =========================================================
// 5. Full-Screen Peach Menu Drawer
// =========================================================
const menuToggle = document.getElementById('menu-toggle');
const menuDrawer = document.getElementById('menu-drawer');

function closeMenu() {
  menuToggle.classList.remove('close');
  menuToggle.setAttribute('aria-expanded', 'false');
  menuDrawer.classList.remove('open');
}

menuToggle.addEventListener('click', () => {
  const willOpen = !menuDrawer.classList.contains('open');
  menuToggle.classList.toggle('close', willOpen);
  menuToggle.setAttribute('aria-expanded', String(willOpen));
  menuDrawer.classList.toggle('open', willOpen);
});

document.querySelectorAll('.js-menu-link').forEach((link) => {
  link.addEventListener('click', closeMenu);
});

// =========================================================
// 6. Online Shop & Sliced Transparent Layers Modals
// =========================================================
const shopModal = document.getElementById('shop-modal');
document.querySelectorAll('.js-open-shop').forEach((btn) => {
  btn.addEventListener('click', () => {
    closeMenu();
    shopModal.hidden = false;
  });
});
document.getElementById('shop-backdrop').addEventListener('click', () => (shopModal.hidden = true));
document.getElementById('shop-close').addEventListener('click', () => (shopModal.hidden = true));

const layersModal = document.getElementById('layers-modal');
document.getElementById('open-layers-btn').addEventListener('click', () => (layersModal.hidden = false));
document.getElementById('layers-backdrop').addEventListener('click', () => (layersModal.hidden = true));
document.getElementById('layers-close').addEventListener('click', () => (layersModal.hidden = true));

window.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') {
    closeMenu();
    shopModal.hidden = true;
    layersModal.hidden = true;
  }
});
