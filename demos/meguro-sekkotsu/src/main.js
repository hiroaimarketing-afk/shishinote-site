// 目黒駅前接骨院（整体院併設） — Interactive Controller (ikebukuro.chiryou-in.biz)

document.addEventListener('DOMContentLoaded', () => {
  initScrollHeaderAndFooterHide();
  initHoursDrawer();
  initBannerCarousel();
  initDirectorToggle();
  initSymptomsAccordion();
  initModals();
  initScrollFades();
});

function initScrollHeaderAndFooterHide() {
  const header = document.getElementById('siteHeader');
  const fixedBar = document.getElementById('fixedCtaBar');
  const hoursDrawer = document.getElementById('hoursDrawer');
  const topBtn = document.getElementById('scrollTopBtn');
  const sitemap = document.getElementById('footerSitemap');

  function onScroll() {
    const y = window.scrollY;
    header?.classList.toggle('is-fixed', y > 50);
    topBtn?.classList.toggle('is-show', y > 320);

    if (sitemap) {
      const rect = sitemap.getBoundingClientRect();
      const nearFooter = rect.top <= window.innerHeight;
      fixedBar?.classList.toggle('is-hidden-footer', nearFooter);
      hoursDrawer?.classList.toggle('is-hidden-footer', nearFooter);
    }
  }

  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();
  topBtn?.addEventListener('click', () => window.scrollTo({ top: 0, behavior: 'smooth' }));
}

function initHoursDrawer() {
  const drawer = document.getElementById('hoursDrawer');
  const btn = document.getElementById('hoursTabBtn');
  if (!drawer || !btn) return;
  btn.addEventListener('click', () => {
    const open = drawer.classList.toggle('is-open');
    btn.setAttribute('aria-expanded', String(open));
  });
}

function initBannerCarousel() {
  const track = document.getElementById('bnrTrack');
  const dots = Array.from(document.querySelectorAll('#bnrDots .c-dot'));
  const prev = document.getElementById('bnrPrev');
  const next = document.getElementById('bnrNext');
  if (!track || !dots.length) return;

  let current = 0;
  const total = dots.length;

  function go(idx) {
    current = (idx + total) % total;
    track.style.transform = `translateX(-${current * 100}%)`;
    dots.forEach((d, i) => d.classList.toggle('is-active', i === current));
  }

  prev?.addEventListener('click', () => go(current - 1));
  next?.addEventListener('click', () => go(current + 1));
  dots.forEach((d) => d.addEventListener('click', () => go(Number(d.dataset.bnr))));

  window.setInterval(() => go(current + 1), 5800);
}

function initDirectorToggle() {
  const btn = document.getElementById('directorMoreBtn');
  const more = document.getElementById('directorMore');
  if (!btn || !more) return;

  btn.addEventListener('click', () => {
    const opening = more.hidden;
    more.hidden = !opening;
    btn.setAttribute('aria-expanded', String(opening));
    btn.textContent = opening ? '▲ 閉じる' : '▼ もっと見る';
  });
}

function initSymptomsAccordion() {
  const box = document.getElementById('symptomAccordion');
  const btn = document.getElementById('accordionTrigger');
  if (!box || !btn) return;

  btn.addEventListener('click', () => {
    const open = box.classList.toggle('is-open');
    btn.textContent = open ? '閉じる' : 'もっと見る';
  });
}

function initModals() {
  const modal = document.getElementById('clinicModal');
  const body = document.getElementById('clinicModalBody');
  if (!modal || !body) return;

  function open(html) {
    body.innerHTML = html;
    modal.hidden = false;
    modal.setAttribute('aria-hidden', 'false');
  }

  function close() {
    modal.hidden = true;
    modal.setAttribute('aria-hidden', 'true');
  }

  document.querySelectorAll('[data-open-tel]').forEach((el) => {
    el.addEventListener('click', () =>
      open(`
        <h3 style="margin:0 0 12px;color:#6A3A06;">お電話でのご予約・ご相談</h3>
        <p style="margin:0 0 16px;font-size:0.9rem;">初めての方も再診の方も、お気軽にお電話ください。</p>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:16px;">
          <a href="tel:0364508219" class="c-btn c-btn--web">初診の方はこちら</a>
          <a href="tel:0364508219" class="c-btn c-btn--line">再診の方はこちら</a>
        </div>
        <p style="margin:0;text-align:center;font-size:1.35rem;font-weight:900;color:#6A3A06;">TEL 03-6450-8219</p>
      `)
    );
  });

  document.querySelectorAll('[data-open-web]').forEach((el) => {
    el.addEventListener('click', () =>
      open(`
        <h3 style="margin:0 0 10px;color:#6A3A06;">24時間 WEB予約</h3>
        <p style="margin:0 0 14px;font-size:0.9rem;">ご希望の日時・症状をお選びいただけます（初回カウンセリング＋施術 約60分）。平日20:45・土日祝も空き枠を確認できます。</p>
        <p style="margin:0;padding:12px;background:#FBF6ED;border-radius:8px;font-size:0.86rem;">JR目黒駅東口から徒歩2分 ／ お着替え無料ご用意</p>
      `)
    );
  });

  document.querySelectorAll('[data-open-line]').forEach((el) => {
    el.addEventListener('click', () =>
      open(`
        <h3 style="margin:0 0 10px;color:#06C755;">公式LINE予約・事前相談</h3>
        <p style="margin:0;font-size:0.9rem;">「お名前・ご希望日時・気になる症状」をトークで送るだけで予約完了。産後ケアや交通事故のご相談もLINEから承っております。</p>
      `)
    );
  });

  const STAFF_DATA = {
    female: {
      name: '小林 結衣（柔道整復師）',
      img: 'assets/sliced/staff_female.jpg',
      text: '産後の骨盤矯正やデスクワークによる首肩こり・冷えケアを得意としています。女性ならではの細やかなお悩みも安心してお話しいただける雰囲気づくりを心がけています。',
    },
    male: {
      name: '渡辺 大輔（柔道整復師）',
      img: 'assets/sliced/staff_male.jpg',
      text: 'スポーツ外傷・ぎっくり腰・慢性腰痛の根本改善を担当しています。再発を防ぐトレーニングやご自宅でのストレッチまで丁寧にお伝えします。',
    },
  };

  document.querySelectorAll('[data-staff]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const s = STAFF_DATA[btn.dataset.staff];
      if (!s) return;
      open(`
        <div style="display:flex;align-items:center;gap:18px;margin-bottom:14px;">
          <img src="${s.img}" alt="${s.name}" style="width:84px;height:84px;border-radius:50%;object-fit:cover;object-position:top;" />
          <h3 style="margin:0;color:#6A3A06;">${s.name}</h3>
        </div>
        <p style="margin:0;font-size:0.92rem;line-height:1.9;">${s.text}</p>
      `);
    });
  });

  document.querySelectorAll('[data-close-modal]').forEach((el) => el.addEventListener('click', close));
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && !modal.hidden) close();
  });
}

function initScrollFades() {
  const items = document.querySelectorAll('.fade-up');
  const io = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add('is-visible');
        io.unobserve(entry.target);
      });
    },
    { threshold: 0.12 }
  );
  items.forEach((el) => io.observe(el));
}
