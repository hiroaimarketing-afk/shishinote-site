const PricingTable = ({ label, columns, rows, featured }) => (
  <>
    <p className="pricing-scroll-hint">表は横にスクロールできます</p>
    <div className="pricing-table-wrap" role="region" aria-label={label} tabIndex="0">
      <table className="pricing-table" aria-label={label}>
        <thead>
          <tr>{columns.map((column, index) => (
            <th key={index} scope="col" className={index === featured ? "pricing-featured" : undefined}>{column}</th>
          ))}</tr>
        </thead>
        <tbody>
          {rows.map(([heading, ...cells], rowIndex) => (
            <tr key={rowIndex}>
              <th scope="row">{heading}</th>
              {cells.map((cell, index) => (
                <td key={index} className={index + 1 === featured ? "pricing-featured" : undefined}>{cell}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  </>
);

const PricingHero = () => (
  <section className="pricing-hero" id="top">
    <Container>
      <nav className="pricing-breadcrumb" aria-label="パンくずリスト">
        <a href="index.html">ホーム</a> ＞ <span aria-current="page">料金プラン</span>
      </nav>
      <h1>買い切り59,800円から。公開後のシシノテ月額は0円にも。</h1>
      <PriceCards cards={[
        { title: "制作費（買い切り）", amount: "59,800円〜", unit: "（税込・初回のみ）" },
        { title: "公開後の保守（任意）", amount: "シシノテ月額 0円〜", unit: "（いつでも切替OK）" },
        { title: "契約縛り・解約金", amount: "なし", unit: "（ドメインもサイトもお店名義）" },
      ]} />
      <Notes lines={[
        "※公開後はWix有料プラン（標準「ライト」プラン目安：月1,000〜1,500円程度）と独自ドメイン実費が別途かかります（お店からWix等へ直接お支払い）。",
      ]} />
      <nav className="pricing-shortcuts" aria-label="料金ページ内メニュー">
        <a href="#plans">制作プラン</a>
        <a href="#maintenance">運用・保守</a>
        <a href="#compare">他社比較</a>
        <a href="#subsidy-teaser">補助金セット</a>
      </nav>
    </Container>
  </section>
);

const Plans = () => (
  <section className="section pricing-section band" id="plans">
    <Container>
      <SectionHead title="制作プラン（買い切り・税込）" lead="お店専用のアカウントで制作。追加請求なし・修正2回込み。" />
      <PriceCards cards={[
        { title: "ライトプラン", amount: "59,800円", unit: "（税込）", lead: "1店舗・1ページの基本構成", features: ["文章たたき台作成＋写真補正5枚", "予約サイト／LINEリンク設置", "公開目安 2〜3週間"] },
        { title: "集客・MEOスタンダード", amount: "98,000円", unit: "（税込）", lead: "検索・SNSから新規予約を増やす", badge: "おすすめ", features: ["ライトの全内容＋写真補正10枚", "Googleマップ(MEO)初期整備", "SNS/LINE導線＋計測初期設定"] },
        { title: "カスタム制作", amount: "120,000円〜", unit: "（税込・事前見積）", lead: "複数ページ・撮影・機能拡張", features: ["複数ページ／複数店舗対応", "WordPress・出張撮影追加可", "業務アプリ連携（bescode）"] },
      ]} />
      <PricingTable label="制作プランの比較" featured={2} columns={["項目", <>ライト<br /><strong>59,800円</strong></>, <>スタンダード<br /><strong>98,000円</strong></>, <>カスタム<br /><strong>120,000円〜</strong></>]} rows={[
        [<><strong>支払条件</strong></>, "着手50%・公開前50%", "着手50%・公開前50%", "事前提示"],
        [<><strong>文章たたき台・予約導線</strong></>, "○", "○", "○"],
        [<><strong>スマホ写真補正＋撮影ガイド</strong></>, "5枚", <><strong>10枚</strong></>, "要件による"],
        [<><strong>スマホ対応・基本SEO・OGP</strong></>, "○", "○", "○"],
        [<><strong>サイト・独自ドメイン初期設定</strong></>, "○", "○", "○"],
        [<><strong>完済時のサイトの管理権限引き渡し</strong></>, "○", "○", "○"],
        [<><strong>Googleマップ(MEO)初期整備</strong></>, "−", <><strong>○</strong></>, "相談可"],
        [<><strong>SNS/LINE導線＋GA4等計測</strong></>, "−", <><strong>○</strong></>, "相談可"],
        [<><strong>修正回数／公開目安</strong></>, <>2回 ／ <strong>2〜3週間</strong></>, <>2回 ／ <strong>3週間</strong></>, "事前提示"],
      ]} />
      <Notes lines={[
        "※ドメインは最初からお店名義です。公開後はWix有料プラン（標準「ライト」目安：月1,000〜1,500円程度／純正予約・EC利用時は上位「コア」等・月2,000円台〜目安）とドメイン実費が別途かかります。",
        "※修正2回は「構成確認1回・完成確認1回」のまとめ出し対応です。",
        "※自社管理プラン選択時は、完済・公開後にサイトの管理権限をお店へ完全引き渡しし、シシノテ側の権限を外します。",
      ]} />
    </Container>
  </section>
);

const Maintenance = () => (
  <section className="section pricing-section" id="maintenance">
    <Container>
      <SectionHead title="公開後の運用・保守（すべて任意）" lead="最低契約期間なし・解約金0円。いつでも「シシノテ月額0円」へ切り替えできます。" />
      <PriceCards cards={[
        { title: "自社管理プラン", amount: "0円", unit: "／月（税込）※", lead: "固定費を最小限にしたい方向け", features: ["サイトの管理権限をお店へ完全引き渡し", "ご自身で文字・写真をいつでも編集OK", "依頼時のみスポット定価で対応"], note: "縛りなし・解約金なし" },
        { title: "おまかせ保守・更新", amount: "4,980円", unit: "／月（税込）※", lead: "更新も管理も丸投げしたい方向け", badge: "人気", features: ["サイトの管理権限をお預かりし更新代行", "月2回まで更新込み（合計30分目安）", "表示確認・設定管理・平日相談対応"], note: "縛りなし・当月末連絡で翌月停止" },
        { title: "集客改善サポート", amount: "14,800円", unit: "／月（税込）※", lead: "毎月アクセスを見て改善したい方向け", features: ["おまかせ保守の全内容を含む", "月1回 簡易レポート（アクセス・MEO）", "導線・文言の改善 月1件（60分目安）"], note: "縛りなし・当月末連絡で翌月停止" },
      ]} />
      <Notes lines={[
        "※上記はシシノテへのお支払い額です。いずれのプランもWix有料プラン（標準「ライト」目安：月1,000〜1,500円程度）・独自ドメイン実費はお店からWix等へ直接お支払いいただきます。",
        "※おまかせ保守・集客改善の月2回更新は翌月繰越なし（超過時はスポット定価）。解約時は日割りなし・シシノテ側のサイトの管理権限を外してお店へ完全返還します。",
      ]} />
      <h3 className="pricing-subsection">必要なときだけ頼めるスポット更新（税込）</h3>
      <PricingTable label="スポット更新の料金" columns={["作業内容", "料金", "例"]} rows={[
        ["軽微な文字・情報の修正", <><strong>3,300円／回</strong></>, "営業時間・料金変更、お知らせ差し替え"],
        ["写真の差し替え・メニュー枠追加", <><strong>5,500円／回</strong></>, "店内・スタッフ写真変更、季節メニュー追加"],
      ]} />
      <Notes lines={[
        "※自社管理からのご依頼時は作業中のみ一時的にサイトの編集権限を付与いただきます。大幅なレイアウト変更は事前見積もり。",
      ]} />
    </Container>
  </section>
);

const CostExamplesAndOptions = () => (
  <section className="section pricing-section band" id="cost-examples">
    <Container>
      <SectionHead title="よくある選び方と2年間の総額目安" lead="「結局いくらかかる？」を代表的な3パターンでまとめました。" />
      <div className="price-grid">
        <article className="price-card">
          <h3>パターンA：最小コスト型</h3>
          <p>ライト ＋ 自社管理（0円）</p>
          <p><strong>初回：59,800円</strong></p>
          <p>月額：<strong>0円</strong>＋サイト維持の実費※</p>
          <p>2年総額目安（サイト維持の実費込）</p>
          <p className="price-amount"><strong>約8.8万円前後</strong> ※</p>
        </article>
        <article className="price-card featured">
          <span className="price-badge">一番人気</span>
          <h3>パターンB：安心スタート→0円切替</h3>
          <p>ライト ＋ 保守6か月 → 自社管理（0円）</p>
          <p><strong>初回：59,800円</strong></p>
          <p>1〜6か月：<strong>4,980円</strong>＋サイト維持の実費※<br />7か月〜：<strong>0円</strong>＋サイト維持の実費※</p>
          <p>2年総額目安（サイト維持の実費込）</p>
          <p className="price-amount"><strong>約11.8万円前後</strong> ※</p>
        </article>
        <article className="price-card">
          <h3>パターンC：集客強化型</h3>
          <p>スタンダード ＋ おまかせ保守</p>
          <p><strong>初回：98,000円</strong></p>
          <p>月額：<strong>4,980円</strong>＋サイト維持の実費※<br />（いつでも0円へ切替OK）</p>
          <p>Googleマップ・SNS集客と<br />季節更新をまとめてお任せ</p>
        </article>
      </div>
      <Notes lines={[
        "※Wix実費は標準「ライト」プラン目安（月1,000〜1,500円程度・ドメイン実費含む）で概算。契約期間やWixの料金改定により変動します。",
      ]} />
      <h3 className="pricing-subsection">追加オプション・拡張メニュー（税込・事前見積もり）</h3>
      <PricingTable label="追加オプション・拡張メニュー" columns={["項目", "料金目安", "内容"]} rows={[
        ["WordPress（ブログ・お知らせ機能）", <><strong>+50,000円〜</strong></>, "お店で記事を自由に投稿できる仕組みを導入"],
        ["プロカメラマン出張撮影", <><strong>+50,000円〜</strong></>, "外観・内観・メニュー・スタッフ撮影"],
        ["複数ページ・複数店舗対応", <><strong>事前見積もり</strong></>, "採用ページ・詳細メニュー・2店舗目追加 等"],
        ["予約管理・業務アプリ連携（bescode）", <><strong>事前見積もり</strong></>, "姉妹サービスと連携した予約・顧客管理開発"],
      ]} />
      <Notes lines={[
        "※MEO初期整備・SNS/LINE導線調整はスタンダード（98,000円）に含まれます。",
      ]} />
    </Container>
  </section>
);

const Compare = () => (
  <section className="section pricing-section" id="compare">
    <Container>
      <SectionHead title="買い切り・月額制・大手制作会社の違い" />
      <PricingTable label="他社サービスとの比較" featured={1} columns={["項目", <><strong>シシノテ</strong><br />（買い切り＋任意保守）</>, <>月額制サブスク型<br />（初期0円タイプ）</>, <>大手制作会社<br />（個別見積もり）</>]} rows={[
        [<><strong>初期費用</strong></>, <><strong>59,800円／98,000円</strong>（定額）</>, <><strong>0円</strong></>, <><strong>30万円以上</strong>が多い</>],
        [<><strong>公開後の月額</strong></>, <><strong>シシノテ0円</strong> または 4,980円〜<br />（別途サイト維持の実費※）</>, "2,980円〜14,800円程度", "別途保守見積もり"],
        [<><strong>最低契約期間</strong></>, <><strong>なし（解約金0円）</strong></>, "12か月等の定めが多い", "契約による"],
        [<><strong>2年間の総額目安</strong></>, <><strong>約8.8万〜11.8万円前後</strong>（サイト維持の実費込※）</>, "約7.2万〜12.0万円程度", "30万円以上＋運用費"],
        [<><strong>3年目以降の維持費</strong></>, <><strong>シシノテ0円＋サイト維持の実費のみ</strong><br />（年約1.2〜1.8万円目安※）</>, <>月額継続が多い<br />（買取可のサービスもあり）</>, "保守費継続または都度見積"],
        [<><strong>ドメイン・権限</strong></>, <><strong>最初からお店名義・権限引き渡し</strong></>, "サービスにより異なる", "制作会社管理の場合あり"],
        [<><strong>素材準備・店舗特化</strong></>, <><strong>原稿・写真補正込み／店舗予約特化</strong></>, "プランによる／汎用構成中心", "別途オプションが多い／大規模向け"],
      ]} />
      <Notes lines={[
        "※シシノテのWix実費は標準「ライト」プラン目安（月1,000〜1,500円程度・ドメイン実費含む）による概算です。",
        "※他社サービスの条件・買取可否・価格は各社ごとに異なります。最新条件をご確認のうえお選びください。",
      ]} />
    </Container>
  </section>
);

const selectSubsidyConsultation = () => window.dispatchEvent(new Event("subsidy-consultation"));

const SubsidyTeaser = () => (
  <section className="section pricing-section band" id="subsidy-teaser">
    <Container>
      <SectionHead title="待てるなら、補助金で「HP＋チラシ」を一括整備" lead="急ぎなら買い切り（2〜3週間公開）。数か月待てるなら、小規模事業者持続化補助金（補助率2/3）対応セットも選べます。" />
      <p className="table-context">すべて採択時・税込支払ベース</p>
      <PricingTable label="補助金対応セットの自己負担目安（採択時）" columns={["補助金対応セット（次回公募向け）", "通常合計（税込）", <>自己負担目安<br />（免税・簡易課税）</>, <>自己負担目安<br />（課税事業者）</>]} rows={[
        [<><strong>ライトHP＋A4チラシ1,000部</strong></>, "103,800円", <><strong>34,600円</strong></>, <><strong>40,891円</strong></>],
        [<><strong>スタンダードHP＋A4チラシ1,000部</strong></>, "142,000円", <><strong>47,334円</strong></>, <><strong>55,940円</strong></>],
        [<><strong>本格販路開拓カスタムセット</strong>（複数ページ・撮影等＋チラシ）</>, "330,000円", <><strong>110,000円</strong></>, <><strong>130,000円</strong></>],
      ]} />
      <aside className="subsidy-notice" aria-labelledby="subsidy-notice-title">
        <h3 id="subsidy-notice-title">補助金ご利用時のご注意</h3>
        <ul>
          <li><strong>審査制・採択保証なし</strong>：不採択の場合は通常買い切りプランへ切替可能です。</li>
          <li><strong>交付決定前の契約・着手・支払は対象外</strong>：事務局の交付決定通知書が届いてから正式契約・着手します。</li>
          <li><strong>先払い・後入金</strong>：先に税込全額をお支払いいただき、実績報告・確定検査後に入金されます。</li>
          <li><strong>HP単独申請不可</strong>：チラシ制作など他の対象経費と組み合わせた販路開拓計画が必要です。</li>
          <li><strong>課税区分で変動</strong>：免税・簡易課税・3割特例と本則課税で補助額が異なります（税理士・商工会等へ要確認）。</li>
          <li><strong>値引き・申請代行なし</strong>：制度ルール上値引き等は行いません。区分分け見積書・資料を用意し、商工会議所・商工会または行政書士をご案内します。</li>
          <li><strong>次回公募（第21回以降）向け</strong>：現在は事前相談・無料見積もり受付中です（要件は公募回により変動）。</li>
        </ul>
      </aside>
      <div className="section-action">
        <Button href="#contact" onClick={selectSubsidyConsultation}>補助金セットの事前相談・見積もりを依頼する</Button>
      </div>
    </Container>
  </section>
);

const PricingFAQ = () => (
  <section className="section pricing-section" id="faq">
    <Container>
      <SectionHead title="料金・契約のよくある質問" />
      <FAQItems items={[
        ["Q. 表示価格以外の追加費用はかかりますか？", "A. お見積り範囲内でのシシノテからの追加請求はありません。公開後はお店からサービス提供元へ直接お支払いいただく実費（標準「ライト」プラン目安：月1,000〜1,500円程度＋独自ドメイン実費）が別途かかります。"],
        ["Q. 支払いのタイミングはいつですか？", "A. 通常の買い切りプランは「着手時50%・公開前50%」の2回払いです。テスト画面をご確認いただき、残金お支払い後に本番公開となります。"],
        ["Q. 保守プラン（4,980円）から途中でシシノテ月額0円に変えられますか？", "A. はい、いつでも変更可能です。最低契約期間・解約金はなく、当月末までのご連絡で翌月停止（日割りなし）。シシノテ側のサイトの管理権限を外してお店へ完全返還します。"],
        ["Q. 文章や写真が揃っていなくても大丈夫ですか？", "A. はい。ヒアリングから文章たたき台を作成し、スマホ撮影のコツ案内と写真補正（ライト5枚／スタンダード10枚）まで制作費に含んでいます。"],
        ["Q. 修正は何回までできますか？", "A. 構成確認時1回・完成確認時1回の計2回（まとめ出し）が料金に含まれています。"],
        ["Q. 途中キャンセルや確認が止まった場合の規定はありますか？", "A. 進行段階に応じた規定があります（構成着手後50%／実装着手後80%／テスト公開後100%、30日以上ご連絡がない場合は一時中断）。ご契約前に書面でご案内します。"],
      ]} />
    </Container>
    <ContactForm />
  </section>
);
