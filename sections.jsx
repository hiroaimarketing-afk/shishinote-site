const usePageMotion = (mainRef) => {
  const [reduced, setReduced] = React.useState(() => window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  const [paused, setPaused] = React.useState(false);

  React.useEffect(() => {
    const preference = window.matchMedia("(prefers-reduced-motion: reduce)");
    const update = () => setReduced(preference.matches);
    preference.addEventListener("change", update);
    return () => preference.removeEventListener("change", update);
  }, []);

  const stopped = paused || reduced;
  React.useEffect(() => {
    document.documentElement.classList.toggle("motion-paused", stopped);
    return () => document.documentElement.classList.remove("motion-paused");
  }, [stopped]);

  React.useEffect(() => {
    if (stopped || !("IntersectionObserver" in window)) return;
    const targets = mainRef.current.querySelectorAll("[data-reveal], .section-head, .faq-grid details, .contact-form");
    const observer = new IntersectionObserver(entries => {
      entries.forEach(({ target, isIntersecting }) => {
        if (!isIntersecting) return;
        target.classList.remove("reveal-pending");
        observer.unobserve(target);
      });
    });

    targets.forEach(target => {
      if (target.getBoundingClientRect().top < window.innerHeight) return;
      target.classList.add("reveal-pending");
      observer.observe(target);
    });
    return () => {
      observer.disconnect();
      targets.forEach(target => target.classList.remove("reveal-pending"));
    };
  }, [mainRef, stopped]);

  return { paused: stopped, reduced, onToggleMotion: () => setPaused(value => !value) };
};

const TopHero = ({ paused, reduced, onToggleMotion }) => (
  <section className="fv" id="top" aria-label="ファーストビュー">
    <div className="fv-mesh-stage" aria-hidden="true">
      <div className="mesh-blob mesh-blob--veil" />
      <div className="mesh-blob mesh-blob--green" />
      <div className="mesh-blob mesh-blob--gold" />
      <div className="mesh-blob mesh-blob--coral" />
      <div className="mesh-blob mesh-blob--mint" />
      <div className="fv-mesh-sheen" />
    </div>
    <div className="fv-grid-lines" aria-hidden="true">
      <span /><span /><span /><span />
    </div>

    <div className="fv-inner">
      <div className="fv-copy">
        <div className="fv-eyebrow">
          <span className="pulse-dot" aria-hidden="true" />
          <span>店舗専門のホームページ制作 — シシノテ</span>
        </div>
        <h1 className="fv-title">
          <span className="line-mask"><span className="line-inner">スマホ写真だけで、</span></span>
          <span className="line-mask"><span className="line-inner"><em className="accent-mark">予約が増える</em>お店の</span></span>
          <span className="line-mask"><span className="line-inner">ホームページを。</span></span>
        </h1>
        <p className="fv-sub">
          撮影の準備も、むずかしい文章づくりも不要です。いつものスマホ写真と手書きメモをお預かりするだけで、街のお客様に選ばれるホームページをまるごとお仕立てします。
        </p>
        <div className="fv-actions">
          <Button href="#contact">30分の無料相談を予約する <span aria-hidden="true">→</span></Button>
          <Button href="#service" variant="secondary">できることを見る <span aria-hidden="true">↓</span></Button>
        </div>
        <ul className="fv-traits" aria-label="シシノテの特徴">
          {["撮影・文章づくりおまかせ", "公開まで 2〜3週間", "スマホ予約導線が標準"].map(trait => (
            <li key={trait}><span className="fv-traits__check" aria-hidden="true">✓</span>{trait}</li>
          ))}
        </ul>
      </div>

      <div className="fv-visual">
        <div className="card-stage">
          <div className="card-stage__aura" aria-hidden="true" />
          <div className="ui-card-photo">
            <img src="assets/hero/smartphone_photo_card_transparent.png" width="1188" height="1024" alt="オーナーが撮影した院内のスマホ写真カード" />
          </div>
          <div className="ui-card-phone">
            <span className="phone-pill"><span className="phone-pill__dot" aria-hidden="true" />完成サイト</span>
            <img src="assets/hero/completed_web_mockup_transparent.png" width="989" height="1593" alt="スマホ写真とメモから完成したみどりの歯科クリニックのスマートフォン向けホームページ" />
          </div>
          <div className="ui-card-memo">
            <img src="assets/hero/memo_note_transparent.png" width="1139" height="1216" alt="駅から近い・丁寧なカウンセリング・子ども連れOKなどのお店の特徴メモ" />
          </div>
          <div className="ui-flow-badge" aria-hidden="true">
            <span>写真・メモ</span><span className="ui-flow-badge__arrow">→</span><span>そのままサイト完成</span>
          </div>
        </div>
      </div>
    </div>

    <div className="fv-footer-bar">
      <a href="#service" className="scroll-cue" aria-label="できることまでスクロール">
        <span className="scroll-cue__circle" aria-hidden="true"><span className="scroll-cue__arrow">↓</span></span>
        <span aria-hidden="true">SCROLL</span>
      </a>
      <button type="button" className="motion-toggle" aria-pressed={paused} onClick={onToggleMotion} disabled={reduced}>
        <span aria-hidden="true">{paused ? "▶" : "❚❚"}</span>
        {reduced ? "動きを停止中（端末設定）" : paused ? "動きを再生" : "動きを停止"}
      </button>
    </div>
  </section>
);

const connectedTools = [
  ["Google", "google"],
  ["Googleマップ", "googlemaps"],
  ["Instagram", "instagram"],
  ["LINE", "line"],
  ["YouTube", "youtube"],
  ["Googleアナリティクス", "googleanalytics"],
  ["WordPress", "wordpress"],
  ["Shopify", "shopify"],
  ["楽天市場", "rakuten"],
  ["Stripe", "stripe"],
  ["Claude", "claude"],
  ["Gemini", "googlegemini"],
  ["Facebook", "facebook"],
  ["X", "x"],
];

const ToolAndPainBar = () => (
  <section className="tool-band" id="pain">
    <Container>
      <h2>おなじみのツールと、つなげて作れます</h2>
      <div className="tool-carousel">
        <div className="tool-track">
          {[false, true].map(duplicate => (
            <ul className="tool-list" key={String(duplicate)} aria-hidden={duplicate || undefined}>
              {connectedTools.map(([name, logo]) => (
                <li key={logo}>
                  <img src={`assets/logos/${logo}.svg`} alt="" width="20" height="20" />
                  {name}
                </li>
              ))}
            </ul>
          ))}
        </div>
      </div>
      <p className="tool-note">※各社のロゴ・名称は、各社の商標または登録商標です。各社との提携や公認を示すものではありません。</p>
      <ul className="pain-list">
        {["スマホ写真しかない", "文章を書く時間がない", "何を載せればいいか分からない"].map(pain => <li key={pain}>{pain}</li>)}
      </ul>
    </Container>
  </section>
);

const ServiceOverview = () => (
  <section className="section" id="service">
    <Container>
      <SectionHead center title="素材ゼロから、予約につながる1ページを。" />
      <div className="value-grid">
        {[
          ["構成・文章たたき台作成", "ヒアリングから文章たたき台を作成", "icon_document_creation_transparent.png"],
          ["スマホ写真補正・撮影ガイド", "スマホ撮影のコツ案内と写真補正", "icon_photo_retouch_transparent.png"],
          ["Googleマップ・SNS・予約導線設計", "Googleマップ・SNSから予約を増やす", "icon_booking_flow_transparent.png"],
          ["将来の業務システム連携", "予約管理・業務アプリ連携（bescode）", "completed_web_mockup_transparent.png"],
        ].map(([title, description, image]) => (
          <article className="value-card" data-reveal="" key={title}>
            <img src={`assets/concepts/${image}`} alt="" loading="lazy" />
            <h3>{title}</h3>
            <p>{description}</p>
          </article>
        ))}
      </div>
    </Container>
  </section>
);

const BeforeAfterCard = ({ before, after, title, desc }) => {
  const [pos, setPos] = React.useState(50);
  const ref = React.useRef(null);
  const dragging = React.useRef(false);

  const move = (clientX) => {
    if (!ref.current) return;
    const rect = ref.current.getBoundingClientRect();
    const x = Math.max(0, Math.min(rect.width, clientX - rect.left));
    setPos((x / rect.width) * 100);
  };

  const onDown = (e) => {
    dragging.current = true;
    const clientX = e.touches ? e.touches[0].clientX : e.clientX;
    move(clientX);
  };
  const onMove = (e) => {
    if (!dragging.current) return;
    const clientX = e.touches ? e.touches[0].clientX : e.clientX;
    move(clientX);
  };
  const onUp = () => { dragging.current = false; };

  React.useEffect(() => {
    window.addEventListener('mousemove', onMove);
    window.addEventListener('mouseup', onUp);
    window.addEventListener('touchmove', onMove, { passive: true });
    window.addEventListener('touchend', onUp);
    return () => {
      window.removeEventListener('mousemove', onMove);
      window.removeEventListener('mouseup', onUp);
      window.removeEventListener('touchmove', onMove);
      window.removeEventListener('touchend', onUp);
    };
  }, []);

  return (
    <div className="ba-card" data-reveal="">
      <div
        className="ba-frame"
        ref={ref}
        style={{ "--pos": pos + "%" }}
        onMouseDown={onDown}
        onTouchStart={onDown}
      >
        <img className="after" loading="lazy" src={after} alt="" />
        <img className="before" loading="lazy" src={before} alt="" />
        <span className="tag before-tag">BEFORE</span>
        <span className="tag after-tag">AFTER</span>
        <div className="handle"></div>
      </div>
      <div className="ba-meta">
        <h4>{title}</h4>
        <p>{desc}</p>
      </div>
    </div>
  );
};

const BeforeAfter = () => (
  <section className="section band" id="ba">
    <Container>
      <SectionHead
        eyebrow="BEFORE / AFTER"
        title={<>スマホ写真が、<br/><span className="accent">Web素材</span>に生まれ変わります。</>}
        lead="お客様からお送りいただいたスマホ写真を、シシノテがWebサイト用に補正・調整します（バーをドラッグして比較できます）。"
      />
      <div className="ba-grid">
        <BeforeAfterCard
          before="assets/demos/before-clinic-user-20260630.png"
          after="assets/demos/after-clinic.png"
          title="歯科クリニック・診療室"
          desc="室内照明だけで撮影した暗い写真を、自然光が差し込むような明るさに。緑の差し色と木目の質感が伝わるトーンに整えます。"
        />
        <BeforeAfterCard
          before="assets/demos/before-cafe-user-20260630.png"
          after="assets/demos/after-cafe.png"
          title="カフェ・モーニング写真"
          desc="影に沈みがちな店内の食卓写真を、シズル感の出る明るさと色味に補正。トーストの焼き色やフルーツの鮮やかさを引き出します。"
        />
        <BeforeAfterCard
          before="assets/demos/before-fitness-user-20260630.png"
          after="assets/demos/after-fitness.png"
          title="パーソナルジム・スタジオ"
          desc="黒い設備とフロアで暗く沈みがちな空間を、間接照明の温度感と素材感が伝わる明るさに。器具の質感も鮮明になります。"
        />
      </div>
    </Container>
  </section>
);
