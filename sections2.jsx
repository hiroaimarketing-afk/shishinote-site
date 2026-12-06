const PORTFOLIO_DATA = {
  clinic: [
    { img: "assets/portfolio/clinic-fv.png", tags: ["歯科", "新規開業"], name: "青葉デンタルクリニック", desc: "初診導線と予約ボタンを整理し、土曜診療の相談につながりやすい構成例。", url: "demos/clinic/" },
    { img: "assets/portfolio/derma-fv.png", tags: ["皮膚科", "美容皮膚科"], name: "つむぎ皮膚科・美容皮膚科", desc: "保険と美容の入口を分け、料金の目安と予約導線を整理した構成例。", url: "demos/derma/" },
  ],
  cafe: [
    { img: "assets/portfolio/cafe-fv.png", tags: ["カフェ", "開業告知"], name: "MADOBA COFFEE & BAKE", desc: "オープン前の告知やメニュー訴求を想定し、SNSから来店へつなげる導線例。", url: "demos/cafe/" },
  ],
  fitness: [
    { img: "assets/portfolio/fitness-fv.png", tags: ["パーソナルジム", "体験予約"], name: "LIFT BASE AOYAMA", desc: "体験予約前の不安を減らすため、料金・設備・トレーナー情報を整理した構成例。", url: "demos/fitness/" },
    { img: "assets/portfolio/strata-tokyo-fv.png", tags: ["高級ジム", "無料相談"], name: "STRATA TOKYO", desc: "完全個室・完全予約制の高級パーソナルジムを想定し、信頼感と成果訴求を前面に出した構成例。", url: "demos/strata-tokyo/" },
  ],
};

const Portfolio = () => {
  const [tab, setTab] = React.useState("clinic");
  const items = PORTFOLIO_DATA[tab] || [];
  const tabs = [
    { key: "clinic",  label: "クリニック・歯科" },
    { key: "cafe",    label: "カフェ・飲食店" },
    { key: "fitness", label: "パーソナルジム" },
  ];
  return (
    <section className="section band" id="works">
      <Container>
        <SectionHead
          center
          eyebrow="WORKS"
          title="制作実績・業種別デモ"
        />
        <div className="tabs">
          {tabs.map(t => (
            <button
              key={t.key}
              type="button"
              className={`tab${tab === t.key ? " active" : ""}`}
              aria-pressed={tab === t.key}
              onClick={() => setTab(t.key)}
            >
              {t.label}
            </button>
          ))}
        </div>
        <div className="portfolio-grid" data-reveal="">
          {items.map((it, i) => (
            <a key={i} className="portfolio-item" href={it.url} aria-label={`${it.name}のデモページを見る`}>
              <div className="portfolio-img"><img loading="lazy" src={it.img} alt={it.name} /></div>
              <div className="portfolio-meta">
                <div className="tag-row">{it.tags.map((t, j) => <span key={j}>{t}</span>)}</div>
                <h4>{it.name}</h4>
                <p>{it.desc}</p>
              </div>
            </a>
          ))}
        </div>
      </Container>
    </section>
  );
};

const Reasons = () => (
  <section className="section" id="why">
    <Container>
      <SectionHead center eyebrow="STRENGTH" title="選ばれる理由" />
      <ol className="value-grid reason-grid">
        {[
          ["素材ゼロから丸投げOK", "文章がなくても、写真がスマホでも大丈夫。ヒアリングから原稿作成・写真補正まで対応します。"],
          ["店舗の予約導線・MEOに特化", "GoogleマップやSNSから来店につながる1ページを。既存予約サイトやLINEと連携できます。"],
          ["公開まで2〜3週間のスピード感", "ヒアリング後は構成と完成時の2回をご確認いただき、公開に向けて進めます。"],
          ["契約縛りなし・ドメインもサイトもお店名義", "公開後はご自身で編集できるサイトをお渡しします。保守は任意で、最低契約期間・解約金はありません。"],
        ].map(([title, description], index) => (
          <li className="value-card" data-reveal="" key={title}>
            <span className="reason-number" aria-hidden="true">0{index + 1}</span>
            <h3>{title}</h3>
            <p>{description}</p>
          </li>
        ))}
      </ol>
    </Container>
  </section>
);

const PricingSummary = () => (
  <section className="section band" id="pricing-summary">
    <Container>
      <SectionHead center eyebrow="PRICING" title="わかりやすい買い切り料金。公開後の月額は0円から。" />
      <PriceCards cards={[
        { title: "ライトプラン", amount: "59,800円", unit: "（税込・買い切り）", lead: "まずはお店の基本情報を1ページで", features: ["原稿作成＋スマホ写真補正5枚", "既存予約サイト／LINE連携", "公開目安 2〜3週間"] },
        { title: "集客・MEOスタンダード", amount: "98,000円", unit: "（税込・買い切り）", badge: "★ おすすめ", lead: "Googleマップ・SNSから予約を増やす", features: ["ライトの全内容＋写真補正10枚", "Googleマップ(MEO)初期整備", "SNS/LINE予約導線・計測設定"] },
      ]} />
      <div className="summary-bar" data-reveal="">
        <p>公開後の保守（任意・縛りなし）：シシノテ月額 <strong>0円</strong>（自社管理）／ <strong>4,980円</strong>（おまかせ）／ <strong>14,800円</strong>（集客改善）</p>
        <p>カスタム制作（複数ページ・撮影・bescode連携等）：<strong>120,000円〜</strong>（事前見積もり）</p>
      </div>
      <Notes lines={[
        "※公開後はWix有料プラン（標準「ライト」プラン目安：月1,000〜1,500円程度）および独自ドメイン等の実費が別途かかります（お店からWix等へ直接お支払い）。",
        "※小規模事業者持続化補助金対応セット（HP＋チラシ／採択時自己負担目安34,600円〜・審査あり・先払い後入金・HP単独不可）もご用意しています。",
      ]} />
      <div className="section-action"><Button href="pricing.html">料金プラン・保守・他社比較の詳細を見る →</Button></div>
    </Container>
  </section>
);

const Flow = () => (
  <section className="section" id="flow">
    <Container>
      <SectionHead center eyebrow="FLOW" title="制作の流れ" />
      <p className="flow-total"><span className="price-badge">合計2〜3週間</span></p>
      <ol className="flow-list" data-reveal="">
        {[
          ["30分無料相談", "業種や必要なページ、素材の状況をお伺いし、進め方をお伝えします。"],
          ["構成・原稿確認", "誰に何を伝えるかを整理し、ページ構成と原稿のたたき台をご確認いただきます。"],
          ["制作・テスト確認", "スマホ写真を補正し、デザインに反映。テスト画面で仕上がりをご確認いただきます。"],
          ["公開・引き渡し", "公開時に動作を確認し、お店でホームページを使い始められるようご案内します。"],
        ].map(([title, description], index) => (
          <li key={title}>
            <span className="step-num">STEP 0{index + 1}</span>
            <h3>{title}</h3>
            <p>{description}</p>
          </li>
        ))}
      </ol>
    </Container>
  </section>
);

const TopFAQ = () => (
  <section className="section band" id="faq">
    <Container>
      <SectionHead center eyebrow="FAQ" title="よくある質問" />
      <FAQItems items={[
        ["素材がなくても頼める？", "はい。ヒアリングから文章たたき台を作成し、スマホ撮影のコツ案内と写真補正（ライト5枚／スタンダード10枚）まで制作費に含んでいます。"],
        ["納期はどれくらい？", "ライトの公開目安は2〜3週間、集客・MEOスタンダードは3週間です。カスタム制作の公開目安は、内容をお伺いしたうえで事前にお伝えします。"],
        ["公開後は自分で直せる？", "はい。お店専用のアカウントで制作します。自社管理プランでは、公開・完済後にサイトの管理権限をお渡しし、ご自身で文字や写真を編集できます。"],
        ["まずは相談だけでもいい？", "もちろんです。無料相談では、現在のお店のGoogleマップやSNS・予約ページの状況を見ながら改善ポイントをお伝えします。"],
      ]} />
      <div className="section-action"><a href="pricing.html#faq">料金・契約の詳しいFAQを見る →</a></div>
    </Container>
  </section>
);
