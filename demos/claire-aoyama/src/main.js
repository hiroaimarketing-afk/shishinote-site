// =========================================================
// 1. Top 2px Scroll Progress Bar & Back-to-Top Visibility
// =========================================================
const progressBar = document.getElementById('scroll-progress');
const toTopBtn = document.getElementById('to-top');
const parallaxEls = Array.from(document.querySelectorAll('[data-parallax]'));
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

let scrollTicking = false;
function onScrollFrame() {
  const scrollY = window.scrollY;
  const maxScroll = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
  const progress = Math.min(1, Math.max(0, scrollY / maxScroll));

  if (progressBar) {
    progressBar.style.setProperty('--p', progress.toFixed(4));
  }
  if (toTopBtn) {
    toTopBtn.classList.toggle('is-show', scrollY > 480);
  }

  // Smooth scroll-linked parallax for Feature side photos
  if (!reducedMotion) {
    const vh = window.innerHeight;
    parallaxEls.forEach((el) => {
      const rect = el.getBoundingClientRect();
      const centerDelta = rect.top + rect.height * 0.5 - vh * 0.5;
      const speed = Number(el.dataset.parallax) || 0.05;
      el.style.setProperty('--py', `${(centerDelta * speed * -1).toFixed(1)}px`);
    });
  }

  scrollTicking = false;
}

window.addEventListener(
  'scroll',
  () => {
    if (!scrollTicking) {
      scrollTicking = true;
      requestAnimationFrame(onScrollFrame);
    }
  },
  { passive: true }
);
onScrollFrame();

if (toTopBtn) {
  toTopBtn.addEventListener('click', () => {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });
}

// =========================================================
// 2. Scroll-Triggered Reveals ([data-anim] + [data-stagger])
// =========================================================
document.querySelectorAll('[data-stagger]').forEach((container) => {
  const stepMs = Number(container.dataset.stagger) || 70;
  const children = container.querySelectorAll(':scope > [data-anim]');
  children.forEach((child, idx) => {
    child.style.transitionDelay = `${idx * stepMs}ms`;
  });
});

const animObserver = new IntersectionObserver(
  (entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add('is-in');
        animObserver.unobserve(entry.target);
      }
    });
  },
  { threshold: 0.05, rootMargin: '0px 0px -20px 0px' }
);

document.querySelectorAll('[data-anim]').forEach((el) => animObserver.observe(el));

// =========================================================
// 3. Doctors Horizontal Carousel Controls
// =========================================================
const doctorsTrack = document.getElementById('doctors-track');
const docPrev = document.getElementById('doc-prev');
const docNext = document.getElementById('doc-next');

if (doctorsTrack && docPrev && docNext) {
  const scrollStep = 310;
  docPrev.addEventListener('click', () => {
    doctorsTrack.scrollBy({ left: -scrollStep, behavior: 'smooth' });
  });
  docNext.addEventListener('click', () => {
    doctorsTrack.scrollBy({ left: scrollStep, behavior: 'smooth' });
  });
}

// =========================================================
// 4. Mobile Menu Drawer
// =========================================================
const burgerBtn = document.getElementById('burger-btn');
const mobileNav = document.getElementById('mobile-nav');

if (burgerBtn && mobileNav) {
  burgerBtn.addEventListener('click', () => {
    const isOpen = !mobileNav.hidden;
    mobileNav.hidden = isOpen;
    burgerBtn.setAttribute('aria-expanded', String(!isOpen));
  });

  mobileNav.querySelectorAll('a').forEach((link) => {
    link.addEventListener('click', () => {
      mobileNav.hidden = true;
      burgerBtn.setAttribute('aria-expanded', 'false');
    });
  });
}

// =========================================================
// 5. WEB Reservation Modal
// =========================================================
const reserveModal = document.getElementById('reserve-modal');
const reserveBackdrop = document.getElementById('r-modal-backdrop');
const reserveClose = document.getElementById('r-modal-close');
const reserveForm = document.getElementById('reserve-form');
const reserveMsg = document.getElementById('r-form-msg');

function openReserveModal() {
  if (!reserveModal) return;
  reserveMsg.hidden = true;
  reserveModal.hidden = false;
}

function closeReserveModal() {
  if (!reserveModal) return;
  reserveModal.hidden = true;
}

document.querySelectorAll('.js-open-reserve').forEach((btn) => {
  btn.addEventListener('click', openReserveModal);
});

if (reserveBackdrop) reserveBackdrop.addEventListener('click', closeReserveModal);
if (reserveClose) reserveClose.addEventListener('click', closeReserveModal);

window.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && reserveModal && !reserveModal.hidden) {
    closeReserveModal();
  }
});

if (reserveForm) {
  reserveForm.addEventListener('submit', (e) => {
    e.preventDefault();
    reserveMsg.textContent = 'ご予約リクエストを受け付けました（デモ送信完了）。担当者より折り返しご連絡いたします。';
    reserveMsg.hidden = false;
    reserveForm.reset();
  });
}
