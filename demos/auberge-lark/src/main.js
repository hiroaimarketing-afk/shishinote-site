// 安曇野 AUBERGE LARK — Motion & Interaction System (higashikawa-perican.com)

document.addEventListener('DOMContentLoaded', () => {
  initSplash();
  initHeroSlideshow();
  initRandomCharReveals();
  initScrollFades();
  initParallax();
  initHamburgerDrawer();
  initFlickerLinks();
  initHamburgerContrast();
  initModals();
});

/* --------------------------------------------------------------------------
   1. Initial Whiteout Splash Overlay
   -------------------------------------------------------------------------- */
function initSplash() {
  const overlay = document.getElementById('pageOverlay');
  if (!overlay) return;
  window.setTimeout(() => overlay.classList.add('is-done'), 420);
}

/* --------------------------------------------------------------------------
   2. Hero Full-Viewport Slideshow (7s interval, 10s zoomUp scale 1.15 -> 1)
   -------------------------------------------------------------------------- */
function initHeroSlideshow() {
  const slides = Array.from(document.querySelectorAll('#fvFixed .fv-slide'));
  if (slides.length <= 1) return;
  let current = 0;

  window.setInterval(() => {
    slides[current].classList.remove('is-active');
    current = (current + 1) % slides.length;
    const next = slides[current];
    const img = next.querySelector('img');
    if (img) {
      img.style.animation = 'none';
      void img.offsetWidth;
      img.style.animation = '';
    }
    next.classList.add('is-active');
  }, 7000);
}

/* --------------------------------------------------------------------------
   3. Signature Random-Order Character Reveal (.js-random-text)
   -------------------------------------------------------------------------- */
function splitToRandomSpans(el) {
  const nodes = Array.from(el.childNodes);
  el.textContent = '';
  const spans = [];

  nodes.forEach((node) => {
    if (node.nodeType === Node.TEXT_NODE) {
      Array.from(node.textContent).forEach((ch) => {
        if (ch === ' ') {
          el.appendChild(document.createTextNode(' '));
        } else {
          const span = document.createElement('span');
          span.className = 'rand-char';
          span.textContent = ch;
          el.appendChild(span);
          spans.push(span);
        }
      });
    } else if (node.nodeName === 'BR') {
      el.appendChild(document.createElement('br'));
    }
  });

  return spans;
}

function playRandomStagger(spans, stepMs = 55) {
  const shuffled = spans.slice().sort(() => Math.random() - 0.5);
  shuffled.forEach((span, idx) => {
    window.setTimeout(() => span.classList.add('is-on'), idx * stepMs);
  });
}

function initRandomCharReveals() {
  const targets = document.querySelectorAll('.js-random-text');
  const scrollTargets = [];

  targets.forEach((el) => {
    const spans = splitToRandomSpans(el);
    const autoDelay = el.dataset.autoPlay;
    if (autoDelay) {
      window.setTimeout(() => playRandomStagger(spans, 42), Number(autoDelay));
    } else {
      scrollTargets.push({ el, spans });
    }
  });

  if (!scrollTargets.length) return;

  const io = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        const found = scrollTargets.find((t) => t.el === entry.target);
        if (found) playRandomStagger(found.spans, 65);
        io.unobserve(entry.target);
      });
    },
    { threshold: 0.25 }
  );

  scrollTargets.forEach((t) => io.observe(t.el));
}

/* --------------------------------------------------------------------------
   4. Scroll Fade Reveals (.fade-anime)
   -------------------------------------------------------------------------- */
function initScrollFades() {
  const items = document.querySelectorAll('.fade-anime');
  const io = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add('is-visible');
        io.unobserve(entry.target);
      });
    },
    { threshold: 0.14, rootMargin: '0px 0px -30px 0px' }
  );
  items.forEach((el) => io.observe(el));
}

/* --------------------------------------------------------------------------
   5. Smooth Downward Parallax on .js-parallax Images
   -------------------------------------------------------------------------- */
function initParallax() {
  const imgs = Array.from(document.querySelectorAll('.js-parallax'));
  if (!imgs.length) return;

  let ticking = false;
  function update() {
    const vh = window.innerHeight;
    imgs.forEach((img) => {
      const rect = img.parentElement.getBoundingClientRect();
      if (rect.bottom < -120 || rect.top > vh + 120) return;
      const progress = (rect.top + rect.height * 0.5) / vh - 0.5;
      const shift = Math.max(-36, Math.min(36, progress * -44));
      img.style.transform = `scale(1.18) translate3d(0, ${shift.toFixed(1)}px, 0)`;
    });
    ticking = false;
  }

  window.addEventListener(
    'scroll',
    () => {
      if (!ticking) {
        ticking = true;
        requestAnimationFrame(update);
      }
    },
    { passive: true }
  );
  update();
}

/* --------------------------------------------------------------------------
   6. 45/55 Split Brown Menu Drawer with Dynamic Preview Swapping
   -------------------------------------------------------------------------- */
function initHamburgerDrawer() {
  const btn = document.getElementById('hamBtn');
  const menu = document.getElementById('hamMenu');
  if (!btn || !menu) return;

  const previews = Array.from(menu.querySelectorAll('.ham-menu__preview'));

  function showPreview(key) {
    previews.forEach((img) => {
      const match = img.dataset.preview === key;
      if (match && !img.classList.contains('is-active')) {
        img.style.animation = 'none';
        void img.offsetWidth;
        img.style.animation = '';
      }
      img.classList.toggle('is-active', match);
    });
  }

  function openMenu() {
    menu.hidden = false;
    menu.setAttribute('aria-hidden', 'false');
    btn.setAttribute('aria-expanded', 'true');
    btn.classList.add('is-open');
    requestAnimationFrame(() => menu.classList.add('is-open'));
    document.body.style.overflow = 'hidden';
  }

  function closeMenu() {
    menu.classList.remove('is-open');
    btn.classList.remove('is-open');
    btn.setAttribute('aria-expanded', 'false');
    menu.setAttribute('aria-hidden', 'true');
    document.body.style.overflow = '';
    window.setTimeout(() => {
      if (!menu.classList.contains('is-open')) menu.hidden = true;
    }, 450);
  }

  btn.addEventListener('click', () => {
    if (menu.classList.contains('is-open')) closeMenu();
    else openMenu();
  });

  menu.querySelectorAll('[data-close-menu]').forEach((el) => {
    el.addEventListener('click', closeMenu);
  });

  menu.querySelectorAll('[data-target-preview]').forEach((link) => {
    link.addEventListener('mouseenter', () => showPreview(link.dataset.targetPreview));
  });

  document.getElementById('openAssetsFromMenu')?.addEventListener('click', () => {
    closeMenu();
    window.setTimeout(() => openAssetsModal(), 260);
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && menu.classList.contains('is-open')) closeMenu();
  });
}

/* --------------------------------------------------------------------------
   7. Random Character Flicker on Nav Hover (.js-flicker)
   -------------------------------------------------------------------------- */
function initFlickerLinks() {
  const links = document.querySelectorAll('.js-flicker');
  links.forEach((link) => {
    const text = link.textContent;
    link.textContent = '';
    const chars = Array.from(text).map((ch) => {
      const span = document.createElement('span');
      span.className = 'flicker-char';
      span.textContent = ch === ' ' ? '\u00A0' : ch;
      link.appendChild(span);
      return span;
    });

    let timers = [];
    link.addEventListener('mouseenter', () => {
      timers.forEach(clearTimeout);
      timers = [];
      const shuffled = chars.slice().sort(() => Math.random() - 0.5);
      shuffled.forEach((span, i) => {
        const t1 = window.setTimeout(() => span.classList.add('is-dim'), i * 32);
        const t2 = window.setTimeout(() => span.classList.remove('is-dim'), i * 32 + 210);
        timers.push(t1, t2);
      });
    });

    link.addEventListener('mouseleave', () => {
      timers.forEach(clearTimeout);
      chars.forEach((s) => s.classList.remove('is-dim'));
    });
  });
}

/* --------------------------------------------------------------------------
   8. Auto-Contrast for Fixed 2-Line Hamburger over Light/Dark Sections
   -------------------------------------------------------------------------- */
function initHamburgerContrast() {
  const btn = document.getElementById('hamBtn');
  const lightSections = document.querySelectorAll('.bg--cream, .bg--gray, .bg--white');
  if (!btn || !lightSections.length) return;

  function check() {
    const y = 54;
    let onLight = false;
    lightSections.forEach((sec) => {
      const r = sec.getBoundingClientRect();
      if (y >= r.top && y <= r.bottom) onLight = true;
    });
    btn.classList.toggle('is-dark', onLight);
  }

  window.addEventListener('scroll', check, { passive: true });
  window.addEventListener('resize', check);
  check();
}

/* --------------------------------------------------------------------------
   9. Info & STEP 2 Assets Inspector Modals
   -------------------------------------------------------------------------- */
const MODAL_CONTENT = {
  'reserve-dining': {
    title: 'レストランご予約（安曇野 LARK）',
    body: 'ランチ（12:00–14:30）・ディナー（18:00 一斉スタート）ともに2日前までの事前予約制です。お電話（0263-88-4129）またはオンライン予約にて承ります。',
  },
  'reserve-stay': {
    title: 'ご宿泊予約（1日2組限定）',
    body: '1泊2食つき ¥29,500〜（税込・お1人様）。チェックイン 15:00／チェックアウト 10:30。ワインチケット10枚セット（¥10,000）は当日フロントにてお求めいただけます。',
  },
  'online-shop': {
    title: 'Lark Cellar オンラインショップ',
    body: '信州・安曇野、塩尻、高山村の自然派ワインを中心に全国へクール便でお届けします。季節のおすすめ3本セット（¥11,800〜）もご用意しています。',
  },
  instagram: {
    title: 'Instagram — @auberge_lark_azumino',
    body: '日々の仕込み風景、北アルプスの季節の移ろい、本日抜栓しているグラスワインのラインナップを更新しています。',
  },
  journal: {
    title: 'JOURNAL — 安曇野だより',
    body: '信州のワイナリー訪問記、薪火料理の季節メニュー、安曇野の暮らしを綴っています。',
  },
  contact: {
    title: 'メールでのお問い合わせ',
    body: 'ご宿泊・レストラン・ワインショップに関するご質問は info@auberge-lark.example または TEL 0263-88-4129（10:00–18:00／火・水定休）までお気軽にご連絡ください。',
  },
};

function openAssetsModal() {
  const m = document.getElementById('assetsModal');
  if (!m) return;
  m.hidden = false;
  m.setAttribute('aria-hidden', 'false');
}

function initModals() {
  const infoModal = document.getElementById('infoModal');
  const infoBody = document.getElementById('infoModalBody');
  const assetsModal = document.getElementById('assetsModal');

  document.querySelectorAll('[data-modal]').forEach((el) => {
    el.addEventListener('click', () => {
      const data = MODAL_CONTENT[el.dataset.modal];
      if (!data || !infoModal || !infoBody) return;
      infoBody.innerHTML = `
        <h2 style="margin:0 0 14px;font-weight:400;font-size:1.35rem;letter-spacing:0.08em;">${data.title}</h2>
        <p style="margin:0;font-family:var(--font-sans);font-size:0.9rem;line-height:2.1;">${data.body}</p>
      `;
      infoModal.hidden = false;
      infoModal.setAttribute('aria-hidden', 'false');
    });
  });

  document.querySelectorAll('[data-close-modal]').forEach((el) => {
    el.addEventListener('click', () => {
      infoModal.hidden = true;
      infoModal.setAttribute('aria-hidden', 'true');
    });
  });

  document.getElementById('openAssetsBtn')?.addEventListener('click', openAssetsModal);
  document.querySelectorAll('[data-close-assets]').forEach((el) => {
    el.addEventListener('click', () => {
      assetsModal.hidden = true;
      assetsModal.setAttribute('aria-hidden', 'true');
    });
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      if (infoModal && !infoModal.hidden) infoModal.hidden = true;
      if (assetsModal && !assetsModal.hidden) assetsModal.hidden = true;
    }
  });
}
