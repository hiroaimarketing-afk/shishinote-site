// =========================================================
// 1. Multi-Layer Pointer Parallax on Sliced Hero Layers
// =========================================================
const heroStage = document.getElementById('hero-stage');
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

if (heroStage && !reducedMotion) {
  window.addEventListener(
    'pointermove',
    (e) => {
      const nx = (e.clientX / window.innerWidth - 0.5) * 2;
      const ny = (e.clientY / window.innerHeight - 0.5) * 2;
      heroStage.style.setProperty('--px', `${(nx * -10).toFixed(1)}px`);
      heroStage.style.setProperty('--py', `${(ny * -7).toFixed(1)}px`);
    },
    { passive: true }
  );
}

// =========================================================
// 2. Scroll Reveal Observer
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
  { threshold: 0.1 }
);

document.querySelectorAll('[data-reveal]').forEach((el, idx) => {
  el.style.transitionDelay = `${(idx % 3) * 80}ms`;
  revealObs.observe(el);
});

// =========================================================
// 3. Trial Booking Modal & Sliced Layers Inspector Modal
// =========================================================
const trialModal = document.getElementById('trial-modal');
const trialBackdrop = document.getElementById('trial-backdrop');
const trialClose = document.getElementById('trial-close');
const trialForm = document.getElementById('trial-form');
const trialMsg = document.getElementById('trial-msg');

document.querySelectorAll('.js-open-trial').forEach((btn) => {
  btn.addEventListener('click', () => {
    trialMsg.hidden = true;
    trialModal.hidden = false;
  });
});

trialBackdrop.addEventListener('click', () => (trialModal.hidden = true));
trialClose.addEventListener('click', () => (trialModal.hidden = true));

trialForm.addEventListener('submit', (e) => {
  e.preventDefault();
  trialMsg.textContent = '体験予約リクエストを受け付けました（デモ送信完了）。恵比寿スタジオでお待ちしております。';
  trialMsg.hidden = false;
  trialForm.reset();
});

const layersModal = document.getElementById('layers-modal');
const openLayersBtn = document.getElementById('open-layers-btn');
const layersBackdrop = document.getElementById('layers-backdrop');
const layersClose = document.getElementById('layers-close');

openLayersBtn.addEventListener('click', () => (layersModal.hidden = false));
layersBackdrop.addEventListener('click', () => (layersModal.hidden = true));
layersClose.addEventListener('click', () => (layersModal.hidden = true));

window.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') {
    trialModal.hidden = true;
    layersModal.hidden = true;
  }
});
