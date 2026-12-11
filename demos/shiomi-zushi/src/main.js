// 相模名物 潮見寿司 — Interactive Motion & UI Controller

document.addEventListener('DOMContentLoaded', () => {
  initSplash();
  initHeroSlider();
  initProductCarousels();
  initScrollReveals();
  initDrawer();
  initModals();
  initLogoContrastObserver();
});

/* --------------------------------------------------------------------------
   1. Initial Loading Splash
   -------------------------------------------------------------------------- */
function initSplash() {
  const splash = document.getElementById('splash');
  if (!splash) return;
  window.setTimeout(() => {
    splash.classList.add('is-done');
  }, 950);
}

/* --------------------------------------------------------------------------
   2. Hero Cloud-Masked Slider (Crossfade + Ken Burns scale 1.0 -> 1.08)
   -------------------------------------------------------------------------- */
function initHeroSlider() {
  const slider = document.getElementById('heroSlider');
  const captionEl = document.getElementById('heroCaption');
  const dots = Array.from(document.querySelectorAll('#heroDots .hero-dot'));
  if (!slider) return;

  const slides = Array.from(slider.querySelectorAll('.hero-cloud__slide'));
  let current = 0;
  let timer = null;

  function goTo(index) {
    current = (index + slides.length) % slides.length;
    slides.forEach((slide, idx) => {
      const active = idx === current;
      slide.classList.toggle('is-active', active);
      if (active) {
        const img = slide.querySelector('img');
        if (img) {
          img.style.animation = 'none';
          void img.offsetWidth;
          img.style.animation = '';
        }
      }
    });
    dots.forEach((dot, idx) => dot.classList.toggle('is-active', idx === current));
    if (captionEl) {
      captionEl.textContent = slides[current].dataset.caption || '';
    }
  }

  function startAuto() {
    clearInterval(timer);
    timer = window.setInterval(() => goTo(current + 1), 6200);
  }

  dots.forEach((dot) => {
    dot.addEventListener('click', () => {
      goTo(Number(dot.dataset.slide));
      startAuto();
    });
  });

  startAuto();
}

/* --------------------------------------------------------------------------
   3. Products Carousels with SVG drawCircle 4.2s Progress Ring
   -------------------------------------------------------------------------- */
function initProductCarousels() {
  const carousels = document.querySelectorAll('[data-carousel]');
  carousels.forEach((carousel) => {
    const slides = Array.from(carousel.querySelectorAll('.product-carousel__slide'));
    const dots = Array.from(carousel.querySelectorAll('.circle-dot'));
    let current = 0;
    let timer = null;

    function activate(index) {
      current = (index + slides.length) % slides.length;
      slides.forEach((s, i) => s.classList.toggle('is-active', i === current));
      dots.forEach((d, i) => {
        d.classList.remove('is-active');
        if (i === current) {
          void d.offsetWidth;
          d.classList.add('is-active');
        }
      });
    }

    function schedule() {
      clearInterval(timer);
      timer = window.setInterval(() => activate(current + 1), 4200);
    }

    dots.forEach((dot) => {
      dot.addEventListener('click', () => {
        activate(Number(dot.dataset.index));
        schedule();
      });
    });

    schedule();
  });
}

/* --------------------------------------------------------------------------
   4. Scroll Reveals (Staggered Vertical Prose + Cutouts + Bowl)
   -------------------------------------------------------------------------- */
function initScrollReveals() {
  const targets = document.querySelectorAll('.reveal-up, .reveal-chef, .reveal-bowl, #aboutProse');
  const io = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        const el = entry.target;
        el.classList.add('is-visible');

        if (el.id === 'aboutProse') {
          const lines = el.querySelectorAll('.about__line');
          lines.forEach((line, idx) => {
            line.style.transitionDelay = `${idx * 105}ms`;
          });
        }
        io.unobserve(el);
      });
    },
    { threshold: 0.14, rootMargin: '0px 0px -40px 0px' }
  );

  targets.forEach((el) => io.observe(el));
}

/* --------------------------------------------------------------------------
   5. Full-Screen 40/60 Split Menu Drawer
   -------------------------------------------------------------------------- */
function initDrawer() {
  const btn = document.getElementById('menuToggle');
  const drawer = document.getElementById('menuDrawer');
  if (!btn || !drawer) return;

  function openDrawer() {
    drawer.hidden = false;
    drawer.setAttribute('aria-hidden', 'false');
    btn.setAttribute('aria-expanded', 'true');
    btn.classList.add('is-open');
    requestAnimationFrame(() => drawer.classList.add('is-open'));
    document.body.style.overflow = 'hidden';
  }

  function closeDrawer() {
    drawer.classList.remove('is-open');
    btn.classList.remove('is-open');
    btn.setAttribute('aria-expanded', 'false');
    drawer.setAttribute('aria-hidden', 'true');
    document.body.style.overflow = '';
    window.setTimeout(() => {
      if (!drawer.classList.contains('is-open')) drawer.hidden = true;
    }, 420);
  }

  btn.addEventListener('click', () => {
    if (drawer.classList.contains('is-open')) closeDrawer();
    else openDrawer();
  });

  drawer.querySelectorAll('[data-close-drawer]').forEach((el) => {
    el.addEventListener('click', closeDrawer);
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && drawer.classList.contains('is-open')) closeDrawer();
  });

  // Quick links inside drawer
  document.getElementById('openMenuModalFromDrawer')?.addEventListener('click', () => {
    closeDrawer();
    window.setTimeout(() => openInfoModal('menu'), 220);
  });

  document.getElementById('openAssetsFromDrawer')?.addEventListener('click', () => {
    closeDrawer();
    window.setTimeout(() => openAssetsModal(), 220);
  });
}

/* --------------------------------------------------------------------------
   6. Interactive Modals (Menu / Take Out / Online Shop / Assets Inspector)
   -------------------------------------------------------------------------- */
const MODAL_DATA = {
  menu: {
    kicker: 'Menu — 店内お品書き',
    title: '小田原本店 お品書き（抜粋）',
    items: [
      ['相模湾 特上地魚にぎり（九貫・お椀付）', '¥3,520'],
      ['小田原名物 金目鯛の姿押し寿司', '¥2,480'],
      ['朝〆 真鯵の棒寿司（柚子胡椒添え）', '¥1,980'],
      ['相模三種押し寿司 盛り合わせ（金目・鯵・厚焼玉子）', '¥2,200'],
      ['特選 海鮮ちらし丸桶（いくら・うに・地魚）', '¥3,300'],
    ],
  },
  takeout: {
    kicker: 'Take Out — お持ち帰り折詰',
    title: 'お持ち帰り・手土産折詰',
    items: [
      ['檜木箱入り 相模三種押し寿司（1〜2名様）', '¥2,580'],
      ['金目鯛姿押し寿司 笹包み（1本）', '¥2,480'],
      ['真鯵の棒寿司（1本）', '¥1,980'],
      ['家族団らん 潮見特選盛り（3〜4名様・要予約）', '¥9,800'],
    ],
  },
  shop: {
    kicker: 'Online Shop — 全国地方発送',
    title: 'お取り寄せ・贈答用セット（クール便）',
    items: [
      ['【定番】檜木箱入り 相模三種押し寿司セット', '¥3,240（税込）'],
      ['【名物】小田原・金目鯛姿押し寿司 2本セット', '¥4,960（税込）'],
      ['【贈答】金目鯛＆真鯵 食べ比べ桐箱ギフト', '¥5,400（税込）'],
    ],
  },
  news: {
    kicker: 'News — お知らせ一覧',
    title: '潮見寿司からのお知らせ',
    items: [
      ['2026.11.18  年末年始の地方発送・おせち押し寿司のご予約〆切について', '地方発送'],
      ['2026.11.04  相模湾の寒金目鯛・真鯵が最盛期を迎えました', '旬の入荷'],
      ['2026.10.22  11月の定休日・お持ち帰り事前予約のご案内', '営業時間'],
      ['2026.10.05  雑誌『湘南・小田原 味めぐり』掲載のお知らせ', 'メディア'],
    ],
  },
  journal: {
    kicker: 'Journal — 潮見だより',
    title: '職人の仕入れ日記・手仕事メモ',
    items: [
      ['2026.11.12  小田原早川漁港の朝競り。今朝の一番は寒金目鯛', '仕入れ日記'],
      ['2026.10.28  なぜ押し寿司は翌日まで美味しいのか。柑橘酢と木枠のひみつ', '手仕事'],
      ['2026.10.14  箱根・小田原散策のお供に「鯵の棒寿司」', 'お店の出来事'],
    ],
  },
};

function openInfoModal(key) {
  const modal = document.getElementById('infoModal');
  const body = document.getElementById('infoModalBody');
  const data = MODAL_DATA[key];
  if (!modal || !body || !data) return;

  const listHtml = data.items
    .map(([name, price]) => `<li><span>${name}</span><span class="modal-price">${price}</span></li>`)
    .join('');

  body.innerHTML = `
    <span class="modal-kicker">${data.kicker}</span>
    <h2 class="modal-title">${data.title}</h2>
    <ul class="modal-menu-list">${listHtml}</ul>
    <p style="margin-top:20px;font-size:0.84rem;color:#4b6175;">
      ※お電話でのご予約・地方発送のご相談：<strong>0465-28-4134</strong>（10:30〜19:30／水曜定休）
    </p>
  `;

  modal.hidden = false;
  modal.setAttribute('aria-hidden', 'false');
}

function openAssetsModal() {
  const modal = document.getElementById('assetsModal');
  if (!modal) return;
  modal.hidden = false;
  modal.setAttribute('aria-hidden', 'false');
}

function initModals() {
  const infoModal = document.getElementById('infoModal');
  const assetsModal = document.getElementById('assetsModal');

  document.querySelectorAll('[data-open-modal]').forEach((btn) => {
    btn.addEventListener('click', () => openInfoModal(btn.dataset.openModal));
  });

  document.querySelectorAll('[data-close-modal]').forEach((el) => {
    el.addEventListener('click', () => {
      if (infoModal) {
        infoModal.hidden = true;
        infoModal.setAttribute('aria-hidden', 'true');
      }
    });
  });

  document.getElementById('openAssetsBtn')?.addEventListener('click', openAssetsModal);
  document.querySelectorAll('[data-close-assets]').forEach((el) => {
    el.addEventListener('click', () => {
      if (assetsModal) {
        assetsModal.hidden = true;
        assetsModal.setAttribute('aria-hidden', 'true');
      }
    });
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      if (infoModal && !infoModal.hidden) {
        infoModal.hidden = true;
        infoModal.setAttribute('aria-hidden', 'true');
      }
      if (assetsModal && !assetsModal.hidden) {
        assetsModal.hidden = true;
        assetsModal.setAttribute('aria-hidden', 'true');
      }
    }
  });
}

/* --------------------------------------------------------------------------
   7. Auto-invert Fixed Logo on Dark Vermilion/Navy Sections
   -------------------------------------------------------------------------- */
function initLogoContrastObserver() {
  const logo = document.getElementById('fixedLogo');
  const products = document.querySelector('.products-section');
  const footer = document.querySelector('.site-footer');
  if (!logo) return;

  function check() {
    const logoRect = logo.getBoundingClientRect();
    const midY = logoRect.top + logoRect.height * 0.5;
    let onDark = false;
    let inFooter = false;
    if (products) {
      const r = products.getBoundingClientRect();
      if (midY >= r.top && midY <= r.bottom) onDark = true;
    }
    if (footer) {
      const rf = footer.getBoundingClientRect();
      if (rf.top <= logoRect.bottom + 40) inFooter = true;
    }
    logo.classList.toggle('is-on-dark', onDark);
    logo.classList.toggle('is-in-footer', inFooter);
  }

  window.addEventListener('scroll', check, { passive: true });
  window.addEventListener('resize', check);
  check();
}
