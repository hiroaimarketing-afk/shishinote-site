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
          ["素材ゼロから丸投げOK", "文章がなくても、写真がスマホでも大丈夫。ヒアリングから原稿作成まで対応します。"],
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
        {
          title: "HPスタートプラン",
          amount: "39,800円",
          unit: "（税込）",
          features: [
            "HP 1ページ",
            "原稿作成・既存予約先／SNS／LINEへのリンク設置",
            "修正：初稿後2回",
            "納期目安：2〜3週間",
            "初年度の支払目安：51,800〜57,800円＋ドメイン実費",
          ],
        },
        {
          title: "きほん揃えプラン",
          amount: "99,800円",
          unit: "（税込）",
          features: [
            "HP 最大5ページ",
            "原稿作成・既存予約先／SNS／LINEへのリンク設置",
            "A4片面チラシ（デザイン1種・印刷用PDF・印刷1,000部・国内1か所配送）",
            "Googleマップ初期整備・GA4基本設定",
            "修正：HPと販促物で各2回",
            "納期目安：4〜5週間（印刷物到着まで）",
            "初年度の支払目安：111,800〜117,800円＋ドメイン実費",
          ],
        },
        {
          title: "ぜんぶ揃えプラン",
          amount: "149,800円",
          unit: "（税込）",
          features: [
            "HP 最大10ページ",
            "原稿作成・既存予約先／SNS／LINEへのリンク設置",
            "A4片面チラシ（デザイン1種・印刷用PDF・印刷1,000部・国内1か所配送）",
            "Googleマップ初期整備・GA4基本設定",
            "SNS投稿画像5点（各1サイズ）",
            "LINEリッチメニュー1点（最大6枠、画像制作・リンク設定）",
            "修正：HPと販促物で各2回",
            "納期目安：5〜7週間（印刷物到着まで）",
            "初年度の支払目安：161,800〜167,800円＋ドメイン実費",
          ],
        },
      ]} />
      <div className="summary-bar" data-reveal="">
        <p>公開後の保守（任意・縛りなし）：シシノテ月額 <strong>0円</strong>（自社管理）／ <strong>4,980円</strong>（おまかせ保守、文章・写真の差し替えは月5回まで）</p>
      </div>
      <Notes lines={[
        "※公開後はWix有料プラン（標準「ライト」プラン目安：月1,000〜1,500円程度）および独自ドメイン等の実費が別途かかります（お店からWix等へ直接お支払い）。",
        "補助金を使う場合のお見積もり相談。制作総額の例は、きほん揃えプラン99,800円（税込）。審査あり。HP単独申請不可。交付決定通知後に契約・発注し、全額支払いと実績報告等を経て補助金が入金される。",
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
        ["素材がなくても頼める？", "原稿はこちらで作成します。お手元にある写真は制作に活用できます。"],
        ["納期はどれくらい？", "制作着手から、HPスタートプランは2〜3週間、きほん揃えプランは4〜5週間、ぜんぶ揃えプランは5〜7週間が目安です。きほん揃えプランとぜんぶ揃えプランは印刷物の到着までの期間です。"],
        ["公開後は自分で直せる？", "はい。お店専用のアカウントで制作します。自社管理プランでは、公開・完済後にサイトの管理権限をお渡しし、ご自身で文字や写真を編集できます。"],
        ["まずは相談だけでもいい？", "もちろんです。無料相談では、現在のお店のGoogleマップやSNS・予約ページの状況を見ながら改善ポイントをお伝えします。"],
      ]} />
      <div className="section-action"><a href="pricing.html#faq">料金・契約の詳しいFAQを見る →</a></div>
    </Container>
  </section>
);
