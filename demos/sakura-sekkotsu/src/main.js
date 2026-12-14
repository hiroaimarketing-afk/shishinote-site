// はりきゅう清風堂 さくら接骨院 — Motion & Interaction Controller (konno-shinkyu-sekkotsu.com)

document.addEventListener('DOMContentLoaded', () => {
  initHeroReady();
  initScrollEffects();
  initReveals();
  initModals();
});

function initHeroReady() {
  requestAnimationFrame(() => {
    document.getElementById('heroCopy')?.classList.add('is-ready');
  });
}

function initScrollEffects() {
  const header = document.getElementById('siteHeader');
  const pageTop = document.getElementById('pageTopBtn');
  const parallaxBox = document.querySelector('.js-parallax-box');

  let ticking = false;
  function onScroll() {
    const y = window.scrollY;
    header?.classList.toggle('is-shrunk', y >= 1);
    pageTop?.classList.toggle('is-show', y > 180);

    if (parallaxBox) {
      const rect = parallaxBox.getBoundingClientRect();
      const vh = window.innerHeight;
      if (rect.bottom > -100 && rect.top < vh + 100) {
        const shift = Math.max(-24, Math.min(24, (rect.top / vh - 0.3) * -28));
        parallaxBox.style.transform = `translate3d(0, ${shift.toFixed(1)}px, 0)`;
      }
    }
    ticking = false;
  }

  window.addEventListener(
    'scroll',
    () => {
      if (!ticking) {
        ticking = true;
        requestAnimationFrame(onScroll);
      }
    },
    { passive: true }
  );
  onScroll();

  pageTop?.addEventListener('click', () => window.scrollTo({ top: 0, behavior: 'smooth' }));
}

function initReveals() {
  const targets = document.querySelectorAll('.reveal-up, #symptomCircles');
  const io = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add('is-visible');
        io.unobserve(entry.target);
      });
    },
    { threshold: 0.16, rootMargin: '0px 0px -30px 0px' }
  );
  targets.forEach((el) => io.observe(el));
}

const MODAL_INFO = {
  acute: {
    title: 'ぎっくり腰・寝違えの急性症状ケア',
    text: '強い痛みを伴う急性期には、患部へ無理な負担をかけずに経絡（ツボ）から筋緊張を緩める鍼施術が効果的です。当日のご連絡も優先してご案内しております（TEL 0467-42-8315）。',
  },
  sports: {
    title: 'スポーツ外傷・故障サポート',
    text: '捻挫・肉離れ・シンスプリント・投球障害など、競技特性を踏まえた手技・鍼灸・テーピングで早期復帰を支えます。',
  },
  women: {
    title: '女性向け鍼灸メニュー',
    text: '冷え性・生理痛・つわり・逆子ケア・産後の体調回復まで、女性スタッフ在籍・専用施術服完備の安心空間で優しく整えます。',
  },
  traffic: {
    title: '交通事故施術（自賠責保険適用）',
    text: '自賠責保険適用により窓口負担0円で施術を受けられます。病院・整形外科との併用通院や保険会社との手続き相談もお任せください。',
  },
  moxa: {
    title: 'お灸けんこう教室（毎月開催）',
    text: 'ご自宅で続けやすい台座灸の使い方と、肩こり・冷え・不眠に役立つツボを少人数で楽しく学べます（参加費 ¥1,000・お灸お土産付）。',
  },
  staff: {
    title: 'スタッフ紹介',
    text: '院長・副院長・女性鍼灸師の3名体制で、お一人おひとりの声に耳を傾けながら温かな施術を心がけております。',
  },
  line: {
    title: '公式LINE予約',
    text: 'お名前・ご希望の日時・気になる症状をメッセージでお送りください。休診日のお問い合わせも翌営業日に折り返しご案内いたします。',
  },
  news: {
    title: '新着情報一覧',
    text: '毎月のお灸けんこう教室の日程や、季節ごとのケア情報・祝日診療予定をお知らせしています。',
  },
};

function initModals() {
  const modal = document.getElementById('sakuraModal');
  const body = document.getElementById('sakuraModalBody');
  if (!modal || !body) return;

  document.querySelectorAll('[data-open-modal]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const data = MODAL_INFO[btn.dataset.openModal];
      if (!data) return;
      body.innerHTML = `<h3 style="margin:0 0 12px;font-family:var(--font-display);font-size:1.35rem;border-bottom:2px solid var(--cyan);padding-bottom:8px;">${data.title}</h3><p style="margin:0;line-height:2;">${data.text}</p>`;
      modal.hidden = false;
      modal.setAttribute('aria-hidden', 'false');
    });
  });

  document.querySelectorAll('[data-close-modal]').forEach((el) => {
    el.addEventListener('click', () => {
      modal.hidden = true;
      modal.setAttribute('aria-hidden', 'true');
    });
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && !modal.hidden) {
      modal.hidden = true;
      modal.setAttribute('aria-hidden', 'true');
    }
  });
}
