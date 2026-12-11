// =========================================================
// 1. Entrance Choreography (matoka.jp veil + blur clear)
// =========================================================
window.addEventListener('DOMContentLoaded', () => {
  requestAnimationFrame(() => {
    document.body.classList.add('is-loaded');
  });
});

// =========================================================
// 2. Hero Ken Burns Crossfade Slider + Pagination Dots
// =========================================================
const slides = Array.from(document.querySelectorAll('.fv-slide'));
const dots = Array.from(document.querySelectorAll('.fv-dot'));
let currentSlide = 0;
let slideTimer = null;

function goToSlide(index) {
  slides.forEach((s, i) => s.classList.toggle('is-active', i === index));
  dots.forEach((d, i) => d.classList.toggle('is-active', i === index));
  currentSlide = index;
}

function startSlider() {
  slideTimer = setInterval(() => {
    goToSlide((currentSlide + 1) % slides.length);
  }, 4800);
}

dots.forEach((dot) => {
  dot.addEventListener('click', () => {
    clearInterval(slideTimer);
    goToSlide(Number(dot.dataset.slide));
    startSlider();
  });
});
startSlider();

// =========================================================
// 3. Persistent Fixed Header Visibility (after Hero)
// =========================================================
const fixedHeader = document.getElementById('fixed-header');
const fvSection = document.getElementById('fv');

const headerObs = new IntersectionObserver(
  (entries) => {
    fixedHeader.classList.toggle('is-visible', !entries[0].isIntersecting);
  },
  { threshold: 0.12 }
);
if (fvSection) headerObs.observe(fvSection);

// =========================================================
// 4. Scroll-Triggered .appear Reveals
// =========================================================
const appearObs = new IntersectionObserver(
  (entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add('is-in');
        appearObs.unobserve(entry.target);
      }
    });
  },
  { threshold: 0.08, rootMargin: '0px 0px -30px 0px' }
);
document.querySelectorAll('.appear').forEach((el) => appearObs.observe(el));

// =========================================================
// 5. PAGE TOP Button
// =========================================================
const pageTopBtn = document.getElementById('pagetop-btn');
if (pageTopBtn) {
  pageTopBtn.addEventListener('click', () => {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });
}

// =========================================================
// 6. Menu / Online Shop & Sliced Layers Modals
// =========================================================
const MENUS = {
  eatin: {
    en: 'EAT IN MENU',
    title: 'イートインお品書き',
    items: [
      ['焼きたて生どら焼き・きな粉バニラアイス添え', '¥880'],
      ['抹茶と焙じ茶の手焼き最中プレート', '¥760'],
      ['鎌倉一番茶・急須淹れ焙じ茶（ホット／アイス）', '¥620'],
      ['宇治抹茶ラテ（和三盆シロップ）', '¥680'],
    ],
  },
  gift: {
    en: 'GIFT MENU',
    title: 'お土産・贈答箱',
    items: [
      ['KotoHa 和紙包み どら焼き6個入', '¥2,400'],
      ['鎌倉最中（抹茶・焙じ茶）8個詰合せ', '¥2,800'],
      ['工房焙煎 焙じ茶リーフ缶＆最中セット', '¥3,600'],
    ],
  },
  takeout: {
    en: 'TAKE OUT MENU',
    title: 'お持ち帰りメニュー',
    items: [
      ['焼きたて鎌倉どら焼き（つぶあん）', '¥380'],
      ['抹茶クリーム最中（1個）', '¥340'],
      ['淹れたて焙じ茶カップ', '¥480'],
    ],
  },
  shop: {
    en: 'ONLINE SHOP',
    title: 'オンラインショップ（全国発送）',
    items: [
      ['【定番】和紙包み どら焼き＆最中ギフト箱', '¥3,200'],
      ['【季節限定】宇治抹茶・焙じ茶最中セット', '¥2,800'],
      ['【お取り寄せ】工房焙煎 焙じ茶ティーバッグ 12包', '¥1,450'],
    ],
  },
};

const kModal = document.getElementById('k-modal');
const kBackdrop = document.getElementById('k-modal-backdrop');
const kClose = document.getElementById('k-modal-close');
const kModalEn = document.getElementById('k-modal-en');
const kModalTitle = document.getElementById('k-modal-title');
const kMenuList = document.getElementById('k-menu-list');

function openMenuModal(key) {
  const data = MENUS[key] || MENUS.shop;
  kModalEn.textContent = data.en;
  kModalTitle.textContent = data.title;
  kMenuList.innerHTML = data.items
    .map(([name, price]) => `<li><span>${name}</span><strong>${price}</strong></li>`)
    .join('');
  kModal.hidden = false;
}

document.querySelectorAll('.js-open-menu').forEach((btn) => {
  btn.addEventListener('click', () => openMenuModal(btn.dataset.menu));
});
document.querySelectorAll('.js-open-shop').forEach((btn) => {
  btn.addEventListener('click', () => openMenuModal('shop'));
});

kBackdrop.addEventListener('click', () => (kModal.hidden = true));
kClose.addEventListener('click', () => (kModal.hidden = true));

const layersModal = document.getElementById('layers-modal');
document.getElementById('open-layers-btn').addEventListener('click', () => (layersModal.hidden = false));
document.getElementById('layers-backdrop').addEventListener('click', () => (layersModal.hidden = true));
document.getElementById('layers-close').addEventListener('click', () => (layersModal.hidden = true));

window.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') {
    kModal.hidden = true;
    layersModal.hidden = true;
  }
});
