import { initHeroKraftBag } from './heroBag3d.js';
import { cafeAudio } from './ambientAudio.js';

// =========================================================
// Data: Single Origin Roasts, Cafe Menu & Tokyo Spaces
// =========================================================
const ROASTS = [
  {
    id: 'ethiopia-gedeb',
    code: 'LOT 042',
    name: 'Ethiopia Yirgacheffe',
    origin: 'Gedeb, 2,150m · Washed',
    notes: 'White Peach, Jasmine, Bergamot',
    price: 2400,
    bagColor: '#c9a67d',
    bagTextColor: '#1d1d1b',
    recipe: '15g Medium-Fine · 240ml @ 92°C · 02:35',
    profile: { Acidity: 88, Sweetness: 82, Body: 56 },
  },
  {
    id: 'colombia-huila',
    code: 'LOT 043',
    name: 'Colombia Pink Bourbon',
    origin: 'Huila, 1,850m · Honey',
    notes: 'Blood Orange, Cane Sugar, Oolong',
    price: 2650,
    bagColor: '#e7e5e0',
    bagTextColor: '#1d1d1b',
    recipe: '16g Medium · 250ml @ 91°C · 02:45',
    profile: { Acidity: 78, Sweetness: 92, Body: 70 },
  },
  {
    id: 'tokyo-blend',
    code: 'HOUSE 01',
    name: 'Kiyosumi House Blend',
    origin: 'Guatemala & Brazil · Medium',
    notes: 'Roasted Hazelnut, Dark Cacao, Fig',
    price: 2100,
    bagColor: '#222220',
    bagTextColor: '#f5f4f1',
    recipe: '18g Fine · 36g Espresso @ 93°C · 00:29',
    profile: { Acidity: 48, Sweetness: 85, Body: 90 },
  },
];

const MENU_ITEMS = [
  {
    num: '01',
    title: 'Hand Drip Pour Over',
    jp: 'シングルオリジン・ハンドドリップ',
    price: '¥780',
    desc: '清澄白河で焙煎した旬のシングルオリジン豆を、セラミックドリッパーで一杯ずつ丁寧に抽出します。',
    image: './assets/menu/pourover.jpg',
    captionRight: '92°C · 15g : 240ml',
    specs: [
      { k: 'EXTRACTION', v: 'Ceramic V-Dripper' },
      { k: 'BEAN CHOICE', v: '3 Single Origins' },
      { k: 'SERVING', v: 'Hot / Iced' },
    ],
  },
  {
    num: '02',
    title: 'Uji Matcha Latte & Canelé',
    jp: '宇治抹茶ラテと焦がしカヌレ',
    price: '¥1,180',
    desc: '京都・宇治の一番茶を点てて低温殺菌ミルクに重ねた抹茶ラテと、毎朝焼き上げるラム香るカヌレのペアリング。',
    image: './assets/menu/matcha.jpg',
    captionRight: 'UJI CEREMONIAL GRADE',
    specs: [
      { k: 'TEA ORIGIN', v: 'Uji, Kyoto' },
      { k: 'PASTRY', v: 'Baked at 07:30' },
      { k: 'MILK OPTION', v: 'Dairy / Oat' },
    ],
  },
  {
    num: '03',
    title: 'Yuzu Espresso Tonic',
    jp: '柚子エスプレッソトニック',
    price: '¥820',
    desc: '華やかな酸味のエチオピア・エスプレッソを、強炭酸トニックと高知県産ゆずピールで仕上げたシグネチャー。',
    image: './assets/menu/tonic.jpg',
    captionRight: 'DOUBLE RISTRETTO · YUZU',
    specs: [
      { k: 'BASE', v: 'Ethiopia Ristretto' },
      { k: 'AROMATIC', v: 'Kochi Yuzu Peel' },
      { k: 'PROFILE', v: 'Crisp & Citrus' },
    ],
  },
];

const SPACES = [
  {
    name: 'Kiyosumi-Shirakawa',
    role: 'ROASTERY & BAR',
    address: '2-14-8 Miyoshi, Koto-ku, Tokyo',
    hours: 'DAILY 08:00 — 18:00',
    openHour: 8,
    closeHour: 18,
  },
  {
    name: 'Yoyogi-Uehara',
    role: 'ESPRESSO STAND',
    address: '1-32-5 Uehara, Shibuya-ku, Tokyo',
    hours: 'DAILY 07:30 — 19:00',
    openHour: 7.5,
    closeHour: 19,
  },
  {
    name: 'Minami-Aoyama',
    role: 'COFFEE SALON',
    address: '5-7-21 Minami-Aoyama, Minato-ku, Tokyo',
    hours: 'TUE–SUN 10:00 — 20:00',
    openHour: 10,
    closeHour: 20,
  },
];

// =========================================================
// 1. Initialize 3D Hero Kraft Coffee Bag
// =========================================================
const heroCanvas = document.getElementById('hero-bag-canvas');
if (heroCanvas) {
  initHeroKraftBag(heroCanvas);
}

// =========================================================
// 2. Ambient Cafe Audio Bar
// =========================================================
const audioBar = document.getElementById('audio-bar');
const audioPlayBtn = document.getElementById('audio-play-btn');
const iconPlay = audioPlayBtn.querySelector('.icon-play');
const iconPause = audioPlayBtn.querySelector('.icon-pause');
const audioFill = document.getElementById('audio-progress-fill');

let audioProgress = 0;
let audioTimer = null;

audioPlayBtn.addEventListener('click', () => {
  const playing = cafeAudio.toggle();
  audioBar.classList.toggle('is-playing', playing);
  iconPlay.hidden = playing;
  iconPause.hidden = !playing;

  if (playing) {
    audioTimer = setInterval(() => {
      audioProgress = (audioProgress + 0.5) % 100;
      audioFill.style.width = `${audioProgress}%`;
    }, 250);
  } else if (audioTimer) {
    clearInterval(audioTimer);
    audioTimer = null;
  }
});

// =========================================================
// 3. Render Roasts Grid (with 3D Card Flip & Bag State)
// =========================================================
const roastGrid = document.getElementById('roast-grid');
const bagCountEl = document.getElementById('bag-count');
const bagTrigger = document.getElementById('bag-trigger');
const bagDrawer = document.getElementById('bag-drawer');
const bagBackdrop = document.getElementById('bag-backdrop');
const bagCloseBtn = document.getElementById('bag-close-btn');
const bagItemsEl = document.getElementById('bag-items');
const bagTotalPriceEl = document.getElementById('bag-total-price');
const bagCheckoutBtn = document.getElementById('bag-checkout-btn');

const bag = [];

function renderBag() {
  const totalQty = bag.reduce((sum, item) => sum + item.qty, 0);
  const totalYen = bag.reduce((sum, item) => sum + item.price * item.qty, 0);
  bagCountEl.textContent = String(totalQty);
  bagTotalPriceEl.textContent = `¥${totalYen.toLocaleString()}`;

  if (bag.length === 0) {
    bagItemsEl.innerHTML = '<p class="bag-empty">Your bag is currently empty.</p>';
    return;
  }

  bagItemsEl.innerHTML = bag
    .map(
      (item) => `
      <div class="bag-item-row">
        <div>
          <strong>${item.name}</strong>
          <div class="mono" style="font-size:11px;color:#8c8a84">250g × ${item.qty}</div>
        </div>
        <span class="mono">¥${(item.price * item.qty).toLocaleString()}</span>
      </div>
    `
    )
    .join('');
}

function addToBag(roast) {
  const existing = bag.find((b) => b.id === roast.id);
  if (existing) {
    existing.qty += 1;
  } else {
    bag.push({ ...roast, qty: 1 });
  }
  renderBag();
  bagDrawer.hidden = false;
}

ROASTS.forEach((roast) => {
  const cell = document.createElement('div');
  cell.className = 'roast-cell';
  cell.innerHTML = `
    <div class="roast-card-3d" tabindex="0" role="button" aria-label="Flip ${roast.name} card for tasting profile">
      <div class="roast-face roast-face-front">
        <div class="roast-top-row mono">
          <span>${roast.code}</span>
          <span>FLIP SPEC ↻</span>
        </div>
        <div class="roast-bag-art">
          <div class="mini-bag" style="background:${roast.bagColor};color:${roast.bagTextColor}">
            <div class="mini-bag-label">
              <div>${roast.code}</div>
              <div>${roast.origin}</div>
            </div>
            <div class="mini-bag-brand">KŌRO</div>
          </div>
        </div>
        <div class="roast-meta-bottom">
          <div>
            <h3 class="roast-name">${roast.name}</h3>
            <p class="roast-notes">${roast.notes}</p>
          </div>
          <div class="roast-actions">
            <span class="roast-price mono">¥${roast.price.toLocaleString()} / 250g</span>
            <button type="button" class="spec-btn add-bag-btn">ADD TO BAG</button>
          </div>
        </div>
      </div>

      <div class="roast-face roast-face-back">
        <div class="roast-top-row mono">
          <span>TASTING PROFILE</span>
          <span>FRONT ↺</span>
        </div>
        <div>
          <h3 class="roast-name" style="margin-bottom:4px">${roast.name}</h3>
          <p class="mono" style="font-size:11px;opacity:0.7">${roast.origin}</p>
          <div class="tasting-bars">
            ${Object.entries(roast.profile)
              .map(
                ([k, v]) => `
              <div class="bar-row mono">
                <div class="bar-row-head"><span>${k.toUpperCase()}</span><span>${v}/100</span></div>
                <div class="bar-track"><div class="bar-fill" style="width:${v}%"></div></div>
              </div>
            `
              )
              .join('')}
          </div>
          <div class="back-recipe mono">
            RECOMMENDED RECIPE<br />${roast.recipe}
          </div>
        </div>
        <div class="roast-actions">
          <span class="roast-price mono">¥${roast.price.toLocaleString()}</span>
          <button type="button" class="spec-btn add-bag-btn">ADD TO BAG</button>
        </div>
      </div>
    </div>
  `;

  const card3d = cell.querySelector('.roast-card-3d');
  card3d.addEventListener('click', (e) => {
    if (e.target.closest('.add-bag-btn')) {
      e.stopPropagation();
      addToBag(roast);
      return;
    }
    card3d.classList.toggle('is-flipped');
  });

  card3d.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      card3d.classList.toggle('is-flipped');
    }
  });

  roastGrid.appendChild(cell);
});

bagTrigger.addEventListener('click', () => {
  renderBag();
  bagDrawer.hidden = false;
});
bagBackdrop.addEventListener('click', () => {
  bagDrawer.hidden = true;
});
bagCloseBtn.addEventListener('click', () => {
  bagDrawer.hidden = true;
});
bagCheckoutBtn.addEventListener('click', () => {
  if (bag.length === 0) return;
  bagItemsEl.innerHTML =
    '<p class="bag-empty mono" style="color:#4d6354">Demo order confirmed. Thank you for visiting KŌRO TOKYO.</p>';
  bag.length = 0;
  bagCountEl.textContent = '0';
  bagTotalPriceEl.textContent = '¥0';
});

// =========================================================
// 4. Interactive Cafe Menu Picker
// =========================================================
const menuListCol = document.getElementById('menu-list-col');
const menuActiveImg = document.getElementById('menu-active-img');
const menuPhotoCaption = document.getElementById('menu-photo-caption');
const menuSpecStrip = document.getElementById('menu-spec-strip');

let activeMenuIdx = 0;

function selectMenu(idx) {
  activeMenuIdx = idx;
  const item = MENU_ITEMS[idx];

  menuListCol.querySelectorAll('.menu-option').forEach((btn, i) => {
    btn.classList.toggle('is-active', i === idx);
  });

  menuActiveImg.classList.add('is-switching');
  setTimeout(() => {
    menuActiveImg.src = item.image;
    menuActiveImg.alt = item.title;
    menuPhotoCaption.innerHTML = `<span>${item.num} / ${item.title.toUpperCase()}</span><span>${item.captionRight}</span>`;
    menuActiveImg.classList.remove('is-switching');
  }, 150);

  menuSpecStrip.innerHTML = item.specs
    .map(
      (s) => `
      <div class="menu-spec-item">
        <span class="menu-spec-k mono">${s.k}</span>
        <span class="menu-spec-v">${s.v}</span>
      </div>
    `
    )
    .join('');
}

MENU_ITEMS.forEach((item, idx) => {
  const btn = document.createElement('button');
  btn.type = 'button';
  btn.className = `menu-option ${idx === 0 ? 'is-active' : ''}`;
  btn.innerHTML = `
    <div class="menu-option-head">
      <span class="mono muted-label">${item.num}</span>
      <span class="mono">${item.price}</span>
    </div>
    <h3 class="menu-option-title">${item.title}</h3>
    <span class="menu-option-jp">${item.jp}</span>
    <p class="menu-option-desc">${item.desc}</p>
  `;
  btn.addEventListener('click', () => selectMenu(idx));
  menuListCol.appendChild(btn);
});
selectMenu(0);

// =========================================================
// 5. Tokyo Spaces & Live JST Analog + Digital Clocks
// =========================================================
const spacesGrid = document.getElementById('spaces-grid');
const headerJst = document.getElementById('header-jst');

const clockRefs = SPACES.map((space) => {
  const card = document.createElement('article');
  card.className = 'space-card';
  card.innerHTML = `
    <div class="space-clock-row">
      <svg class="analog-clock" viewBox="0 0 60 60" aria-hidden="true">
        <circle cx="30" cy="30" r="28" fill="none" stroke="#1d1d1b" stroke-width="1" />
        <line class="hand-hour" x1="30" y1="30" x2="30" y2="15" stroke="#1d1d1b" stroke-width="1.8" stroke-linecap="round" />
        <line class="hand-min" x1="30" y1="30" x2="30" y2="10" stroke="#1d1d1b" stroke-width="1.2" stroke-linecap="round" />
        <line class="hand-sec" x1="30" y1="30" x2="30" y2="8" stroke="#b87333" stroke-width="0.9" stroke-linecap="round" />
        <circle cx="30" cy="30" r="2" fill="#1d1d1b" />
      </svg>
      <span class="status-pill mono">
        <span class="status-dot"></span>
        <span class="status-text">OPEN NOW</span>
      </span>
    </div>
    <div>
      <span class="eyebrow mono" style="margin-bottom:4px">${space.role}</span>
      <h3 class="space-name">${space.name}</h3>
      <p class="space-address">${space.address}</p>
    </div>
    <div class="space-hours mono">${space.hours}</div>
  `;
  spacesGrid.appendChild(card);

  return {
    space,
    hourHand: card.querySelector('.hand-hour'),
    minHand: card.querySelector('.hand-min'),
    secHand: card.querySelector('.hand-sec'),
    statusPill: card.querySelector('.status-pill'),
    statusText: card.querySelector('.status-text'),
  };
});

function updateTokyoClocks() {
  const now = new Date();
  const tokyoParts = new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Asia/Tokyo',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false,
  }).formatToParts(now);

  const hh = Number(tokyoParts.find((p) => p.type === 'hour').value);
  const mm = Number(tokyoParts.find((p) => p.type === 'minute').value);
  const ss = Number(tokyoParts.find((p) => p.type === 'second').value);

  headerJst.textContent = `TOKYO ${String(hh).padStart(2, '0')}:${String(mm).padStart(2, '0')} JST`;

  const secDeg = ss * 6;
  const minDeg = mm * 6 + ss * 0.1;
  const hourDeg = (hh % 12) * 30 + mm * 0.5;
  const decimalHour = hh + mm / 60;

  clockRefs.forEach(({ space, hourHand, minHand, secHand, statusPill, statusText }) => {
    hourHand.setAttribute('transform', `rotate(${hourDeg} 30 30)`);
    minHand.setAttribute('transform', `rotate(${minDeg} 30 30)`);
    secHand.setAttribute('transform', `rotate(${secDeg} 30 30)`);

    const isOpen = decimalHour >= space.openHour && decimalHour < space.closeHour;
    statusPill.classList.toggle('is-closed', !isOpen);
    statusText.textContent = isOpen ? 'OPEN NOW' : 'CLOSED';
  });
}

updateTokyoClocks();
setInterval(updateTokyoClocks, 1000);

// =========================================================
// 6. Scroll-Triggered Word Reveal (Subframe word-reveal)
// =========================================================
document.querySelectorAll('.reveal-words').forEach((el) => {
  const words = el.textContent.trim().split(/\s+/);
  el.innerHTML = words
    .map(
      (word, i) =>
        `<span class="reveal-word-mask"><span class="reveal-word-inner" style="transition-delay:${Math.min(i * 38, 460)}ms">${word}</span></span>`
    )
    .join('');
});

const revealObserver = new IntersectionObserver(
  (entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add('is-revealed');
        revealObserver.unobserve(entry.target);
      }
    });
  },
  { threshold: 0.18 }
);

document.querySelectorAll('.reveal-words').forEach((el) => revealObserver.observe(el));

// =========================================================
// 7. Scroll-Linked Parallax Plates (Subframe parallax-plates)
// =========================================================
const parallaxImgs = Array.from(document.querySelectorAll('[data-parallax-speed]'));
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

function updateParallaxPlates() {
  if (reducedMotion) return;
  const vh = window.innerHeight;
  parallaxImgs.forEach((img) => {
    const rect = img.parentElement.getBoundingClientRect();
    if (rect.bottom < 0 || rect.top > vh) return;
    const progress = (rect.top + rect.height * 0.5 - vh * 0.5) / vh;
    const speed = Number(img.dataset.parallaxSpeed) || 0.12;
    const offsetPct = -10 + progress * speed * 100;
    img.style.transform = `translateY(${offsetPct.toFixed(2)}%)`;
  });
}

let rafQueued = false;
window.addEventListener(
  'scroll',
  () => {
    if (!rafQueued) {
      rafQueued = true;
      requestAnimationFrame(() => {
        updateParallaxPlates();
        rafQueued = false;
      });
    }
  },
  { passive: true }
);
updateParallaxPlates();

// =========================================================
// 8. Magnetic Hover Buttons (Subframe magnetic-button)
// =========================================================
if (!reducedMotion) {
  document.querySelectorAll('.magnetic-btn').forEach((btn) => {
    btn.addEventListener('pointermove', (e) => {
      const rect = btn.getBoundingClientRect();
      const dx = (e.clientX - (rect.left + rect.width / 2)) * 0.18;
      const dy = (e.clientY - (rect.top + rect.height / 2)) * 0.24;
      btn.style.transform = `translate(${dx.toFixed(1)}px, ${dy.toFixed(1)}px)`;
    });
    btn.addEventListener('pointerleave', () => {
      btn.style.transform = 'translate(0, 0)';
    });
  });
}

// =========================================================
// 9. Newsletter Form
// =========================================================
const newsletterForm = document.getElementById('newsletter-form');
const newsletterEmail = document.getElementById('newsletter-email');
const newsletterStatus = document.getElementById('newsletter-status');

newsletterForm.addEventListener('submit', (e) => {
  e.preventDefault();
  if (!newsletterEmail.value.trim()) return;
  newsletterStatus.textContent = `REGISTERED: ${newsletterEmail.value.trim()} — SEE YOU AT THE NEXT ROAST.`;
  newsletterStatus.hidden = false;
  newsletterEmail.value = '';
});
