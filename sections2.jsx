const PORTFOLIO_DATA = {
  clinic: [
    { img: "assets/portfolio/claire-aoyama-fv.jpg", tags: ["精密歯科", "リッチモーション"], name: "CLAIRE AOYAMA DENTAL", desc: "南青山の精密歯科・審美・インプラント専門院を想定し、2分割FVやパララックス・チーム医療図解で魅せる構成例。", url: "demos/claire-aoyama/" },
    { img: "assets/portfolio/clinic-komorebi-fv.jpg", tags: ["内科・小児科", "ファミリー"], name: "こもれびファミリークリニック", desc: "二子玉川のかかりつけ医院を想定し、温かみのあるトーンと分かりやすい初診導線を整えた構成例。", url: "demos/clinic-komorebi/" },
    { img: "assets/portfolio/clinic-lumiere-fv.jpg", tags: ["美容皮膚科", "ラグジュアリー"], name: "LUMIÈRE CLINIC GINZA", desc: "銀座の美容皮膚科・予防医療を想定し、上質感のあるアイボリー＆ゴールド基調でまとめた構成例。", url: "demos/clinic-lumiere/" },
    { img: "assets/portfolio/clinic-arc-fv.jpg", tags: ["審美歯科", "鋭角エディトリアル"], name: "ARC DENTAL OMOTESANDO", desc: "表参道の審美歯科・矯正専門院を想定し、全面写真と極細罫線で精密さを伝える建築的レイアウト。", url: "demos/clinic-arc/" },
    { img: "assets/portfolio/clinic-tsumugi-fv.jpg", tags: ["心療内科・漢方", "和モダン"], name: "つむぎ心療・漢方クリニック", desc: "吉祥寺の心療内科・漢方内科を想定し、アーチ窓と縦書き・余白で安心感を演出した構成例。", url: "demos/clinic-tsumugi/" },
    { img: "assets/portfolio/clinic-kinetics-fv.jpg", tags: ["スポーツ整形", "ダークテック"], name: "KINETICS ORTHO ROPPONGI", desc: "六本木のスポーツ整形・リハビリ施設を想定し、斜め分割と数値HUDで先進性を訴求する構成例。", url: "demos/clinic-kinetics/" },
  ],
  cafe: [
    { img: "assets/portfolio/auberge-lark-fv.jpg", tags: ["オーベルジュ・宿泊", "静謐エディトリアル"], name: "安曇野 AUBERGE LARK", desc: "安曇野のワインオーベルジュを想定し、10秒ズームアウトFV・ランダム1文字出現・45:55ブラウンメニュー・白線間取り図で魅せる構成例。", url: "demos/auberge-lark/" },
    { img: "assets/portfolio/shiomi-zushi-fv.jpg", tags: ["老舗寿司・押し寿司", "和風エディトリアル"], name: "相模名物 潮見寿司", desc: "小田原の老舗押し寿司・地魚にぎり処を想定し、雲形マスクFV・縦書き演出・職人透過カットアウト・固定カーテンリビールで魅せる構成例。", url: "demos/shiomi-zushi/" },
    { img: "assets/portfolio/from-canele-studio-fv.jpg", tags: ["焼菓子専門店", "モーショングラフィックス"], name: "FROM CANELÉ STUDIO", desc: "代々木上原のカヌレ専門店を想定し、楕円カプセルFV・2軸浮遊モチーフ・ぼかし透かし文字で魅せる構成例。", url: "demos/from-canele-studio/" },
    { img: "assets/portfolio/kotoha-kamakura-fv.jpg", tags: ["和菓子・茶寮", "和モダン"], name: "KotoHa（コトハ）鎌倉", desc: "鎌倉・長谷の和菓子と焙じ茶の工房を想定し、縦書きレールや1+3モザイク・和紙質感で静謐に魅せる構成例。", url: "demos/kotoha-kamakura/" },
    { img: "assets/portfolio/koro-tokyo-fv.jpg", tags: ["3D演出", "スペシャルティ珈琲"], name: "KŌRO TOKYO", desc: "都内3店舗のロースタリー＆カフェを想定し、3Dクラフト紙バッグやフリップカード・建築パララックスで魅せる構成例。", url: "demos/koro-tokyo/" },
    { img: "assets/portfolio/cafe-kuroha-fv.jpg", tags: ["自家焙煎珈琲", "クラフト"], name: "KUROHA ROASTERY", desc: "清澄白河の焙煎所を想定し、豆のこだわりや抽出メニューを落ち着いたトーンで魅せる構成例。", url: "demos/cafe-kuroha/" },
    { img: "assets/portfolio/cafe-sola-fv.jpg", tags: ["ベーカリー", "オールデイカフェ"], name: "SOLA BAKE & TABLE", desc: "中目黒のベーカリーカフェを想定し、焼き立てパンやモーニングの魅力を軽やかに伝える構成例。", url: "demos/cafe-sola/" },
    { img: "assets/portfolio/cafe-wakaba-fv.jpg", tags: ["日本茶・抹茶", "和ミニマル"], name: "茶寮 若葉", desc: "神楽坂の日本茶甘味処を想定し、和紙調の余白と抹茶色で静謐な佇まいを表現した構成例。", url: "demos/cafe-wakaba/" },
    { img: "assets/portfolio/cafe-nocturne-fv.jpg", tags: ["純喫茶", "レトロクラシック"], name: "珈琲館 ノクターン", desc: "神保町の自家焙煎純喫茶を想定し、深煎りの空気感と夜のレコード時間を重厚に描いた構成例。", url: "demos/cafe-nocturne/" },
    { img: "assets/portfolio/cafe-veranda-fv.jpg", tags: ["ボタニカル", "ブランチ"], name: "VERANDA BOTANICAL CAFE", desc: "代官山の温室カフェを想定し、光と植物に包まれたテラス体験やブランチメニューを訴求する構成例。", url: "demos/cafe-veranda/" },
  ],
  fitness: [
    { img: "assets/portfolio/noct-tokyo-fv.jpg", tags: ["完全個室", "サウナ併設ジム"], name: "NOCT TOKYO", desc: "恵比寿・代官山の完全個室パーソナルジムを想定し、多層パララックスと光輪演出で研ぎ澄まされた世界観を描く構成例。", url: "demos/noct-tokyo/" },
    { img: "assets/portfolio/aurea-tokyo-fv.jpg", tags: ["完全個室", "パーソナルジム"], name: "AUREA TOKYO", desc: "表参道・南青山の高級パーソナルジムを想定し、静謐な上質感と無料カウンセリング導線を両立した構成例。", url: "demos/aurea-tokyo/" },
    { img: "assets/portfolio/gym-serene-fv.jpg", tags: ["ピラティス", "ウェルネス"], name: "SERENE BODY STUDIO", desc: "恵比寿のマシンピラティススタジオを想定し、清潔感ある余白と体験予約のしやすさを重視した構成例。", url: "demos/gym-serene/" },
    { img: "assets/portfolio/gym-volt-fv.jpg", tags: ["24Hジム", "ファンクショナル"], name: "VOLT LAB SHIBUYA", desc: "渋谷の24Hパフォーマンスジムを想定し、ダーク基調と強いタイポグラフィで熱量を伝える構成例。", url: "demos/gym-volt/" },
    { img: "assets/portfolio/gym-knock-fv.jpg", tags: ["暗闇ボクシング", "ネオンダーク"], name: "KNOCK BOXING CLUB", desc: "麻布十番の暗闇ボクシングジムを想定し、45分セッションの爽快感と手ぶら体験を訴求する構成例。", url: "demos/gym-knock/" },
    { img: "assets/portfolio/gym-forge-fv.jpg", tags: ["クロスフィット", "インダストリアル"], name: "FORGE CROSS TRAINING", desc: "目黒のファンクショナルジムを想定し、無骨なスチール調とWODプログラム紹介を整理した構成例。", url: "demos/gym-forge/" },
    { img: "assets/portfolio/gym-aqua-fv.jpg", tags: ["プール・サウナ", "リゾートスパ"], name: "AQUA & FLOW WELLNESS", desc: "二子玉川のプール＆リカバリー施設を想定し、開放的なリゾート感と施設体験導線を整えた構成例。", url: "demos/gym-aqua/" },
  ],
  seitai: [
    { img: "assets/portfolio/hinata-shinkyu-fv.jpg", tags: ["鍼灸専門", "地域密着・温活"], name: "ひなた鍼灸院", desc: "松本・安曇野のはり・きゅう専門治療院を想定し、ひまわりイエローの有機カーブFV・縦書きキャッチ・医師推薦ジグザグカードで魅せる構成例。", url: "demos/hinata-shinkyu/" },
    { img: "assets/portfolio/meguro-sekkotsu-fv.jpg", tags: ["接骨院・整体", "駅近・予約特化"], name: "目黒駅前接骨院（整体院併設）", desc: "目黒駅徒歩2分の接骨・整体院を想定し、スライド式営業時間タブ・透過症状アイコン・8ステップ導線で予約につなげる構成例。", url: "demos/meguro-sekkotsu/" },
    { img: "assets/portfolio/sakura-sekkotsu-fv.jpg", tags: ["鍼灸・接骨", "急性・女性ケア"], name: "はりきゅう清風堂 さくら接骨院", desc: "鎌倉・大船の鍼灸接骨院を想定し、有機ブロブFV・水滴モチーフ・ホバーで現れる円形症状カードで安心感を伝える構成例。", url: "demos/sakura-sekkotsu/" },
  ],
};

const Portfolio = () => {
  const [tab, setTab] = React.useState("clinic");
  const items = PORTFOLIO_DATA[tab] || [];
  const tabs = [
    { key: "clinic",  label: "クリニック・歯科（6）" },
    { key: "cafe",    label: "カフェ・飲食店（10）" },
    { key: "fitness", label: "ジム・フィットネス（7）" },
    { key: "seitai",  label: "整体院・マッサージサロン（3）" },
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
          {items.map((it) => (
            <a key={it.url} className="portfolio-item" href={it.url} aria-label={`${it.name}のデモページを見る`}>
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
          amount: "98,000円",
          unit: "（税込）",
          features: [
            "HP 最大5ページ",
            "原稿作成・既存予約先／SNS／LINEへのリンク設置",
            "A4片面チラシ（デザイン1種・印刷用PDF・印刷1,000部・国内1か所配送）",
            "Googleマップ初期整備・GA4基本設定",
            "修正：HPと販促物で各2回",
            "納期目安：4〜5週間（印刷物到着まで）",
            "初年度の支払目安：110,000〜116,000円＋ドメイン実費",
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
        "補助金を使う場合のお見積もり相談。制作総額の例は、きほん揃えプラン98,000円（税込）。審査あり。HP単独申請不可。交付決定通知後に契約・発注し、全額支払いと実績報告等を経て補助金が入金される。",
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
