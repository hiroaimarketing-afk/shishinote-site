// ひなた鍼灸院 — Motion & Interaction Controller (kimura-hari.com)

document.addEventListener('DOMContentLoaded', () => {
  initHeroIntro();
  initHeroSlideshow();
  initScrollReveals();
  initPageTop();
  initRemodal();
});

function initHeroIntro() {
  const lines = document.getElementById('heroTaglines');
  const badge = document.getElementById('heroBadge');
  requestAnimationFrame(() => {
    lines?.classList.add('is-ready');
    badge?.classList.add('is-ready');
  });
}

function initHeroSlideshow() {
  const slides = Array.from(document.querySelectorAll('#heroSlides .hero__slide'));
  if (slides.length <= 1) return;
  let idx = 0;
  window.setInterval(() => {
    slides[idx].classList.remove('is-active');
    idx = (idx + 1) % slides.length;
    slides[idx].classList.add('is-active');
  }, 5500);
}

function initScrollReveals() {
  const targets = document.querySelectorAll('.reveal-up, .reveal-from-right, .reveal-from-left');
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
  targets.forEach((el) => io.observe(el));
}

function initPageTop() {
  const btn = document.getElementById('pageTop');
  if (!btn) return;
  window.addEventListener(
    'scroll',
    () => btn.classList.toggle('is-show', window.scrollY > 400),
    { passive: true }
  );
  btn.addEventListener('click', () => window.scrollTo({ top: 0, behavior: 'smooth' }));
}

const MODAL_TEXTS = {
  reserve: {
    title: 'ご予約・お問い合わせ',
    body: 'ひなた鍼灸院は待ち時間ゼロの完全予約制です。お電話（TEL.0263-31-8420）にてご希望の日時・お悩みをお知らせください。受付：火・木・金 8:30–20:00／土日 10:00–18:00（月・水・祝定休）。',
  },
  notice: {
    title: '初めてご来院される方へのご案内',
    body: '初回は丁寧なカウンセリングを含め約70〜80分お時間をいただいております（初診料 ¥1,500＋施術料 ¥6,000／税込）。ゆったりとしたお着替えをご用意しておりますので、お仕事帰りでもそのままお越しいただけます。',
  },
  reason1: {
    title: '01｜「はり・きゅう専門」で積んできた確かな技術',
    body: '痛みの出ている箇所だけでなく、東洋医学の視点から全身の巡り・冷え・自律神経のバランスを読み取り、髪の毛ほどの細い使い捨て鍼で心地よく整えます。',
  },
  reason2: {
    title: '02｜治る「しくみ」を一緒に育てる',
    body: '施術後の良い状態を保つため、ご自宅で簡単に続けられるお灸のツボや呼吸法、日々の食事・睡眠リズムまでお一人おひとりに合わせてお伝えしています。',
  },
  reason3: {
    title: '03｜地域の医療機関との密な連携実績',
    body: '必要な検査や西洋医学的アプローチが望ましい場合は、松本市内の連携クリニックと情報共有を行い、患者さまにとって最善の医療選択をサポートいたします。',
  },
  rec1: {
    title: '桜井 健一郎 医師からの推薦メッセージ',
    body: '「私自身、長年の肩こりと疲労感に悩んでいた折にひなた鍼灸院で施術を受け、痛みのない繊細な鍼と温かなお灸の心地よさに驚きました。現代医学の知識も深く、安心して患者さまをご紹介できる先生です。」',
  },
  rec2: {
    title: '森田 勝彦 先生からの推薦メッセージ',
    body: '「古典の脈診を大切にしながら、妊娠中や産後のお母さまにも負担の少ない優しい施術を徹底されています。松本・安曇野エリアで信頼して体を任せられる貴重な鍼灸院です。」',
  },
  'menu-pain': {
    title: '01｜痛みケア（約60分／¥6,000）',
    body: 'ぎっくり腰・慢性腰痛・首肩こり・頭痛・坐骨神経痛など、つらい痛みの根本原因にアプローチします。',
  },
  'menu-ladies': {
    title: '02｜レディース・マタニティケア（約60分／¥6,000）',
    body: '横向き・仰向けなどお体に負担のない体勢で、つわり・逆子・むくみ・産後疲労を優しくケアします。',
  },
  'menu-infertility': {
    title: '03｜妊活・不妊ケア（約60分／¥6,500）',
    body: '基礎体温やクリニックでの周期に合わせ、骨盤内の血流改善と心身の緊張緩和を行います。',
  },
  'menu-daily': {
    title: '04｜日常ケア・未病治（約50分／¥5,500）',
    body: '不調が表面化する前に月1〜2回の定期メンテナンスで、ぐっすり眠れる軽やかな体を維持します。',
  },
};

function initRemodal() {
  const modal = document.getElementById('remodal');
  const body = document.getElementById('remodalBody');
  if (!modal || !body) return;

  document.querySelectorAll('[data-open-modal]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const data = MODAL_TEXTS[btn.dataset.openModal];
      if (!data) return;
      body.innerHTML = `<h3 class="remodal-h3">${data.title}</h3><p style="margin:0;line-height:1.95;">${data.body}</p>`;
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
