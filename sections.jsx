const TopHero = () => (
  <section className="top-hero" id="top">
    <Container className="top-hero-layout">
      <div className="top-hero-copy">
        <Eyebrow>店舗向けホームページ制作「シシノテ」</Eyebrow>
        <h1>スマホ写真だけで、<wbr />予約が増えるお店の<wbr />ホームページを。</h1>
        <p>美容室・飲食店・ジムなど小規模店舗専門。文章も写真補正も、ヒアリングからまるごとお任せ。</p>
        <div className="top-hero-actions">
          <Button href="#contact" large>30分の無料相談を予約する</Button>
          <a href="#works">制作実績を見る ↓</a>
        </div>
      </div>
      <img className="top-hero-image" src="assets/concepts/shishinote-fv-v2-right-visual-clean.png" width="895" height="620" alt="スマホ写真と箇条書きのメモから、写真補正・文章作成・予約導線を経て完成した店舗サイトのイメージ" fetchpriority="high" />
    </Container>
  </section>
);

const ToolAndPainBar = () => (
  <section className="tool-band" id="pain">
    <Container>
      <h2>おなじみのツールと、つなげて作れます</h2>
      <ul className="tool-list">
        {["Googleマップ", "Instagram", "LINE", "既存予約サイト", "Wix"].map(tool => <li key={tool}>{tool}</li>)}
      </ul>
      <p className="tool-note">※サービス名は各社の商標または登録商標です。</p>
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
          ["Wix制作＆将来の業務システム連携", "予約管理・業務アプリ連携（bescode）", "completed_web_mockup_transparent.png"],
        ].map(([title, description, image]) => (
          <article className="value-card" key={title}>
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
    <div className="ba-card">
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
