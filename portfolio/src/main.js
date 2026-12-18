import { WORKS, MEDIA_LABELS } from './data.js';

document.addEventListener('DOMContentLoaded', () => {
  initIntroMotion();
  initPawCursor();

  const page = document.body.dataset.page;
  if (page === 'top') initTopPage();
  if (page === 'works') initWorksPage();
  if (page === 'detail') initDetailPage();
});

/* ==========================================================================
   INTRO LOADING CURTAIN & FV REVEAL
   ========================================================================== */
function initIntroMotion() {
  const curtain = document.getElementById('introCurtain');
  if (!curtain) return;

  const prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (prefersReduced) {
    curtain.classList.add('is-done');
    document.body.classList.add('is-ready');
    return;
  }

  let finished = false;
  const finishIntro = () => {
    if (finished) return;
    finished = true;
    curtain.classList.add('is-leaving');
    // Trigger staggered FV reveal slightly after curtain begins lifting
    window.setTimeout(() => {
      document.body.classList.add('is-ready');
    }, 140);
    window.setTimeout(() => {
      curtain.classList.add('is-done');
    }, 820);
  };

  // Click to skip immediately if desired
  curtain.addEventListener('click', finishIntro, { once: true });

  // Auto-lift briskly once progress bar completes
  window.setTimeout(finishIntro, 920);
}

/* ==========================================================================
   PAW CURSOR FOLLOWER + WALKING FOOTPRINT TRAIL
   ========================================================================== */
function initPawCursor() {
  const isDesktopPointer = window.matchMedia('(hover: hover) and (pointer: fine)').matches;
  const prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!isDesktopPointer || prefersReduced) return;

  const trailLayer = document.createElement('div');
  trailLayer.className = 'paw-trail-layer';
  trailLayer.setAttribute('aria-hidden', 'true');

  const cursor = document.createElement('div');
  cursor.className = 'paw-cursor';
  cursor.setAttribute('aria-hidden', 'true');
  cursor.innerHTML = `
    <div class="paw-cursor__inner">
      <img src="../assets/shishinote-logo-mark.png" alt="" class="paw-cursor__img" />
    </div>
  `;

  document.body.append(trailLayer, cursor);

  let targetX = window.innerWidth / 2;
  let targetY = window.innerHeight / 2;
  let curX = targetX;
  let curY = targetY;
  let angle = 0;
  let visible = false;

  let lastStepX = null;
  let lastStepY = null;
  let stepSide = 1;
  const STEP_DISTANCE = 68;
  const MAX_STEPS = 14;

  const interactiveSelector = 'a, button, select, [data-zoom], .cat-card, .work-card, .archive-card';

  const spawnFootprint = (x, y, rad) => {
    // Alternate left/right paw offset perpendicular to travel direction
    const offset = 9 * stepSide;
    stepSide *= -1;
    const px = x + Math.cos(rad + Math.PI / 2) * offset;
    const py = y + Math.sin(rad + Math.PI / 2) * offset;
    const deg = (rad * 180) / Math.PI + 90;

    const step = document.createElement('span');
    step.className = 'paw-step';
    step.style.setProperty('--x', `${px}px`);
    step.style.setProperty('--y', `${py}px`);
    step.style.setProperty('--r', `${deg.toFixed(1)}deg`);

    trailLayer.appendChild(step);
    while (trailLayer.children.length > MAX_STEPS) {
      trailLayer.firstElementChild?.remove();
    }
    step.addEventListener('animationend', () => step.remove(), { once: true });
  };

  window.addEventListener(
    'pointermove',
    (e) => {
      if (e.pointerType !== 'mouse') return;
      targetX = e.clientX;
      targetY = e.clientY;

      if (!visible) {
        visible = true;
        curX = targetX;
        curY = targetY;
        lastStepX = targetX;
        lastStepY = targetY;
        cursor.classList.add('is-visible');
      }

      if (lastStepX !== null && lastStepY !== null) {
        const dx = targetX - lastStepX;
        const dy = targetY - lastStepY;
        const dist = Math.hypot(dx, dy);
        if (dist >= STEP_DISTANCE) {
          const rad = Math.atan2(dy, dx);
          spawnFootprint(targetX, targetY, rad);
          lastStepX = targetX;
          lastStepY = targetY;
        }
      }
    },
    { passive: true }
  );

  document.addEventListener('pointerover', (e) => {
    const hit = e.target instanceof Element && e.target.closest(interactiveSelector);
    cursor.classList.toggle('is-hover', Boolean(hit));
  });

  window.addEventListener('pointerdown', (e) => {
    if (e.pointerType !== 'mouse') return;
    cursor.classList.add('is-down');
    const rad = ((angle - 90) * Math.PI) / 180;
    spawnFootprint(e.clientX, e.clientY, rad);
  });

  window.addEventListener('pointerup', () => {
    cursor.classList.remove('is-down');
  });

  document.addEventListener('mouseleave', () => {
    visible = false;
    cursor.classList.remove('is-visible');
  });

  const tick = () => {
    const dx = targetX - curX;
    const dy = targetY - curY;
    curX += dx * 0.16;
    curY += dy * 0.16;

    // Smoothly tilt paw toward movement direction when moving
    if (Math.hypot(dx, dy) > 1.2) {
      const targetAngle = Math.atan2(dy, dx) * (180 / Math.PI) + 90;
      let diff = ((targetAngle - angle + 540) % 360) - 180;
      angle += diff * 0.14;
    }

    // Offset slightly to bottom-right so native pointer tip stays unobstructed
    const renderX = curX + 14;
    const renderY = curY + 14;
    cursor.style.transform = `translate3d(${renderX.toFixed(1)}px, ${renderY.toFixed(1)}px, 0) translate(-50%, -50%) rotate(${angle.toFixed(1)}deg)`;

    window.requestAnimationFrame(tick);
  };

  window.requestAnimationFrame(tick);
}

/* ==========================================================================
   LEVEL 1: TOP PAGE (4 Selected Case Studies)
   ========================================================================== */
function initTopPage() {
  const grid = document.getElementById('selectedGrid');
  if (!grid) return;

  const featured = WORKS.filter((w) => w.featured);
  grid.innerHTML = featured
    .map((w, i) => {
      const tags = ['WEB', w.flyer ? 'A4チラシ' : null, w.social ? 'SNS' : null, w.line ? 'LINE' : null]
        .filter(Boolean)
        .map((t) => `<span>${t}</span>`)
        .join('');
      return `
        <a href="work.html?slug=${w.slug}" class="work-card" style="animation-delay:${i * 70}ms">
          <div class="work-card__media">
            <img src="${w.web}" alt="${w.name}" loading="lazy" />
          </div>
          <div class="work-card__meta">
            <h3 class="work-card__name">${w.name}</h3>
            <span class="work-card__cat">${w.industryLabel} / ${w.area}</span>
          </div>
          <p class="work-card__desc">${w.summary}</p>
          <div class="work-card__tags">${tags}</div>
        </a>`;
    })
    .join('');
}

/* ==========================================================================
   LEVEL 2: WORKS ARCHIVE PAGE (Media Filter + Industry + Grid/List View)
   ========================================================================== */
function initWorksPage() {
  const params = new URLSearchParams(window.location.search);
  let activeMedia = MEDIA_LABELS[params.get('media')] ? params.get('media') : 'all';
  let activeIndustry = 'all';
  let activeView = 'grid';

  const container = document.getElementById('worksContainer');
  const titleEl = document.getElementById('worksPageTitle');
  const crumbEl = document.getElementById('crumbCurrent');
  const industrySelect = document.getElementById('industrySelect');
  const mediaBtns = Array.from(document.querySelectorAll('#mediaTabs .media-tab'));
  const viewBtns = Array.from(document.querySelectorAll('.view-btn'));

  function syncHeader() {
    const label = activeMedia === 'all' ? '制作実績一覧' : `${MEDIA_LABELS[activeMedia]} 制作実績`;
    if (titleEl) titleEl.textContent = label;
    if (crumbEl) crumbEl.textContent = activeMedia === 'all' ? 'WORKS' : MEDIA_LABELS[activeMedia];
    mediaBtns.forEach((b) => b.classList.toggle('is-active', b.dataset.media === activeMedia));
    viewBtns.forEach((b) => b.classList.toggle('is-active', b.dataset.view === activeView));
  }

  function render() {
    if (!container) return;
    syncHeader();

    let list = WORKS.filter((w) => activeIndustry === 'all' || w.industry === activeIndustry);
    if (activeMedia !== 'all' && activeMedia !== 'web') {
      list = list.filter((w) => Boolean(w[activeMedia]));
    }

    const imgKey = activeMedia === 'all' ? 'web' : activeMedia;

    if (activeView === 'grid') {
      container.innerHTML = `<div class="works-grid works-grid--${activeMedia}">${list
        .map(
          (w, i) => `
            <a href="work.html?slug=${w.slug}" class="archive-card" style="animation-delay:${Math.min(i * 45, 240)}ms">
              <div class="archive-card__media">
                <img src="${w[imgKey]}" alt="${w.name}" loading="lazy" />
              </div>
              <div class="archive-card__meta">
                <span class="archive-card__name">${w.name}</span>
                <span class="archive-card__cat">${w.industryLabel}</span>
              </div>
            </a>`
        )
        .join('')}</div>`;
    } else {
      const first = list[0] || WORKS[0];
      container.innerHTML = `
        <div class="index-layout">
          <ul class="index-list" id="archiveIndexList">
            ${list
              .map(
                (w, i) => `
                  <li>
                    <a href="work.html?slug=${w.slug}" class="index-row${i === 0 ? ' is-active' : ''}" data-list-idx="${i}">
                      <span class="index-row__num">${String(i + 1).padStart(2, '0')}</span>
                      <span class="index-row__name">${w.name}</span>
                      <span class="index-row__cat">${w.industryLabel}</span>
                    </a>
                  </li>`
              )
              .join('')}
          </ul>
          <aside class="index-preview" id="archivePreview">
            <div class="index-preview__img-wrap">
              <img id="pvImg" src="${first[imgKey]}" alt="${first.name}" />
            </div>
            <h3 id="pvName">${first.name}</h3>
            <p id="pvDesc">${first.summary}</p>
            <a href="work.html?slug=${first.slug}" class="btn-solid" id="pvLink">詳細ページを見る →</a>
          </aside>
        </div>`;

      const rows = Array.from(container.querySelectorAll('.index-row'));
      rows.forEach((row) => {
        row.addEventListener('mouseenter', () => {
          const idx = Number(row.dataset.listIdx);
          const item = list[idx];
          if (!item) return;
          rows.forEach((r, rIdx) => r.classList.toggle('is-active', rIdx === idx));
          document.getElementById('pvImg').src = item[imgKey];
          document.getElementById('pvName').textContent = item.name;
          document.getElementById('pvDesc').textContent = item.summary;
          document.getElementById('pvLink').href = `work.html?slug=${item.slug}`;
        });
      });
    }
  }

  mediaBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      activeMedia = btn.dataset.media;
      const url = new URL(window.location.href);
      if (activeMedia === 'all') url.searchParams.delete('media');
      else url.searchParams.set('media', activeMedia);
      window.history.replaceState({}, '', url);
      render();
    });
  });

  industrySelect?.addEventListener('change', () => {
    activeIndustry = industrySelect.value;
    render();
  });

  viewBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      activeView = btn.dataset.view;
      render();
    });
  });

  render();
}

/* ==========================================================================
   LEVEL 3: INDIVIDUAL CASE DETAIL PAGE (work.html?slug=...)
   ========================================================================== */
function initDetailPage() {
  const root = document.getElementById('detailRoot');
  if (!root) return;

  const params = new URLSearchParams(window.location.search);
  const slug = params.get('slug');
  const idx = Math.max(0, WORKS.findIndex((w) => w.slug === slug));
  const work = WORKS[idx] || WORKS[0];
  const prevWork = WORKS[(idx - 1 + WORKS.length) % WORKS.length];
  const nextWork = WORKS[(idx + 1) % WORKS.length];

  document.title = `${work.name}｜シシノテ ポートフォリオ`;

  const scopeList = ['ホームページ', work.flyer ? 'A4チラシ' : null, work.social ? 'SNS投稿' : null, work.line ? 'LINEリッチメニュー' : null]
    .filter(Boolean)
    .join(' ／ ');

  const collateralHtml = work.flyer
    ? `
      <section class="detail-collateral">
        <div class="sec-bar">
          <div>
            <span class="sec-kicker">COLLATERAL DESIGN</span>
            <h2 class="sec-title">統一デザインで展開した販促物（3媒体）</h2>
          </div>
        </div>

        <div class="media-showcase-stack">
          <!-- 02. A4 Flyer -->
          <article class="media-row">
            <div class="media-row__info">
              <div class="media-row__badge-line">
                <span class="media-row__num">02</span>
                <span class="media-row__use">店頭配布・ポスティング用</span>
              </div>
              <h3 class="media-row__title">A4チラシ</h3>
              <p class="media-row__desc">
                ホームページと同じ配色・フォント・写真トーンで仕上げたA4片面チラシです。近隣へのポスティングや店頭設置から、違和感なくWeb予約・来店へつなげます。
              </p>
              <button type="button" class="btn-outline" data-zoom="${work.flyer}">A4チラシを大きく見る ↗</button>
            </div>
            <div class="media-row__visual media-row__visual--flyer" data-zoom="${work.flyer}">
              <img src="${work.flyer}" alt="${work.name} A4チラシ" />
            </div>
          </article>

          <!-- 03. SNS Post (Instagram) -->
          <article class="media-row">
            <div class="media-row__info">
              <div class="media-row__badge-line">
                <span class="media-row__num">03</span>
                <span class="media-row__use">Instagram フィード・告知用</span>
              </div>
              <h3 class="media-row__title">SNS投稿画像</h3>
              <p class="media-row__desc">
                Instagramのプロフィール一覧に並んだときも世界観が揃う正方形フィード投稿デザイン。新メニューやキャンペーン告知にそのまま展開できます。
              </p>
              <button type="button" class="btn-outline" data-zoom="${work.social}">SNS投稿を大きく見る ↗</button>
            </div>
            <div class="media-row__visual media-row__visual--sns" data-zoom="${work.social}">
              <div class="mock-sns-frame">
                <div class="mock-sns-head">
                  <span class="mock-sns-avatar"></span>
                  <strong>${work.name}</strong>
                  <span class="mock-sns-tag">Instagram</span>
                </div>
                <img src="${work.social}" alt="${work.name} SNS投稿画像" />
              </div>
            </div>
          </article>

          <!-- 04. LINE Rich Menu -->
          <article class="media-row">
            <div class="media-row__info">
              <div class="media-row__badge-line">
                <span class="media-row__num">04</span>
                <span class="media-row__use">LINE公式アカウント トーク画面下部</span>
              </div>
              <h3 class="media-row__title">LINEリッチメニュー</h3>
              <p class="media-row__desc">
                友だち登録後のトーク画面下部に常駐するリッチメニュー。予約・メニュー確認・アクセス案内へ1タップで到達できる分かりやすいタイル設計です。
              </p>
              <button type="button" class="btn-outline" data-zoom="${work.line}">LINEリッチメニューを大きく見る ↗</button>
            </div>
            <div class="media-row__visual media-row__visual--line" data-zoom="${work.line}">
              <div class="mock-line-phone">
                <div class="mock-line-head">
                  <span>‹</span>
                  <strong>${work.name} 公式LINE</strong>
                  <span>≡</span>
                </div>
                <div class="mock-line-chat">
                  <span class="mock-line-bubble">ご予約・メニュー確認は下のメニューからどうぞ</span>
                </div>
                <div class="mock-line-menu">
                  <img src="${work.line}" alt="${work.name} LINEリッチメニュー" />
                </div>
              </div>
            </div>
          </article>
        </div>
      </section>`
    : '';

  root.innerHTML = `
    <nav class="breadcrumb" aria-label="パンくずリスト">
      <a href="./">TOP</a>
      <span>/</span>
      <a href="works.html">WORKS</a>
      <span>/</span>
      <span>${work.name}</span>
    </nav>

    <section class="detail-hero">
      <div class="detail-hero__top">
        <div>
          <span class="sec-kicker">${work.industryLabel} — ${work.area}</span>
          <h1 class="detail-hero__title">${work.name}</h1>
        </div>
        <a href="${work.demoUrl}" target="_blank" rel="noopener" class="btn-accent">実稼働デモサイトを見る ↗</a>
      </div>

      <div class="detail-hero__fv" data-zoom="${work.web}">
        <img src="${work.web}" alt="${work.name} ホームページFV" />
      </div>

      <div class="detail-meta-grid">
        <dl class="detail-spec">
          <div><dt>業種</dt><dd>${work.industryLabel}</dd></div>
          <div><dt>想定エリア</dt><dd>${work.area}</dd></div>
          <div><dt>制作範囲</dt><dd>${scopeList}</dd></div>
        </dl>
        <div class="detail-intent">
          <h2>デザインの意図・構成</h2>
          <p>${work.intent}</p>
        </div>
      </div>
    </section>

    ${collateralHtml}

    <nav class="detail-pager" aria-label="前後の制作実績">
      <a href="work.html?slug=${prevWork.slug}">← ${prevWork.name}</a>
      <a href="works.html" class="text-arrow-link">制作実績一覧へ戻る</a>
      <a href="work.html?slug=${nextWork.slug}">${nextWork.name} →</a>
    </nav>
  `;

  // Lightbox Zoom
  const modal = document.getElementById('zoomModal');
  const zoomImg = document.getElementById('zoomImg');
  root.querySelectorAll('[data-zoom]').forEach((el) => {
    el.addEventListener('click', () => {
      if (!modal || !zoomImg) return;
      zoomImg.src = el.dataset.zoom;
      modal.hidden = false;
      modal.setAttribute('aria-hidden', 'false');
    });
  });

  const close = () => {
    if (!modal) return;
    modal.hidden = true;
    modal.setAttribute('aria-hidden', 'true');
  };
  document.querySelectorAll('[data-close-zoom]').forEach((el) => el.addEventListener('click', close));
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && modal && !modal.hidden) close();
  });
}
