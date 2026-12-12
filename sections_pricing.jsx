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
      <h1>買い切り39,800円から。公開後のシシノテ月額は0円にも。</h1>
      <PriceCards cards={[
        { title: "制作費（買い切り）", amount: "39,800円〜", unit: "（税込・初回のみ）" },
        { title: "公開後の保守（任意）", amount: "シシノテ月額 0円〜", unit: "（いつでも切替OK）" },
        { title: "契約縛り・解約金", amount: "なし", unit: "（ドメインもサイトもお店名義）" },
      ]} />
      <Notes lines={[
        "※公開後はWix有料プラン（標準「ライト」プラン目安：月1,000〜1,500円程度）と独自ドメイン実費が別途かかります（お店からWix等へ直接お支払い）。",
      ]} />
      <nav className="pricing-shortcuts" aria-label="料金ページ内メニュー">
        <a href="#plans">制作プラン</a>
        <a href="#maintenance">運用・保守</a>
        <a href="#cost-examples">追加メニュー</a>
        <a href="#timeline">納期</a>
        <a href="#scope">対応範囲</a>
        <a href="#compare">他社比較</a>
        <a href="#subsidy-teaser">補助金</a>
      </nav>
    </Container>
  </section>
);

const Plans = () => (
  <section className="section pricing-section band" id="plans">
    <Container>
      <SectionHead title="制作費（税込・買い切り）" lead="お店専用のアカウントで制作します。" />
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
      <Notes lines={[
        "公開後はWix有料プラン（月1,000〜1,500円程度）と独自ドメインの実費を契約先へ直接お支払いいただきます。",
        "初年度の支払目安は、自社管理でWixライトを12か月利用する場合の概算です。",
      ]} />
    </Container>
  </section>
);

const Maintenance = () => (
  <section className="section pricing-section" id="maintenance">
    <Container>
      <SectionHead title="月額費（税込）" lead="最低契約期間なし・解約金0円。自社管理へ切り替えできます。" />
      <PriceCards cards={[
        { title: "自社管理", amount: "0円", unit: "／月（税込）", features: ["シシノテへの月額費用なし", "公開時に管理権限を引き渡し", "更新手順をお渡しし、公開後は店舗で更新"] },
        { title: "おまかせ保守", amount: "4,980円", unit: "／月（税込）", features: ["公開後の更新サポート（任意）", "更新は月5回まで（文章・写真の差し替え）"] },
      ]} />
      <Notes lines={[
        "公開後はWix有料プラン（月1,000〜1,500円程度）と独自ドメインの実費を契約先へ直接お支払いいただきます。",
        "おまかせ保守を12か月利用する場合は、初年度の支払目安に59,760円が加わります。",
      ]} />
    </Container>
  </section>
);

const AddOnMenu = () => (
  <section className="section pricing-section band" id="cost-examples">
    <Container>
      <SectionHead title="追加メニュー（税込）" />
      <PricingTable label="追加メニュー" columns={["項目", "料金", "内容"]} rows={[
        ["A4片面チラシ", <strong>16,500円〜</strong>, "デザイン1種＋印刷用PDF"],
        ["チラシ印刷・増刷 1,000部", <strong>8,800円目安</strong>, "1,000部。標準紙・国内1か所配送。きほん揃えとぜんぶ揃えには標準の1,000部が含まれます"],
        ["SNS投稿画像3点", <strong>11,000円</strong>, "各1サイズ"],
        ["LINEリッチメニュー", <strong>11,000円〜</strong>, "1点・最大6枠。店舗アカウントに設定"],
        ["定型ページ追加", <strong>16,500円／ページ</strong>, "合意したページ構成への追加。既存デザインを使い、原稿とスマホ調整込み"],
        ["Wix予約の初期設定", <strong>33,000円〜</strong>, "1店舗・担当者1人・サービス3件まで。対応するWix有料プランの実費は別途"],
        ["モーション", <strong>22,000円〜</strong>, "定型の演出1セクション"],
        ["Googleマップ初期整備／GA4基本設定", <strong>11,000円〜／各</strong>, "店舗1拠点／サイト1件"],
        ["チラシ＋SNSセット", <strong>25,300円</strong>, "A4片面チラシのデザイン・印刷用PDFとSNS投稿画像3点。HPスタートプランと合わせて65,100円。チラシ印刷1,000部・配送込みなら73,900円が目安"],
      ]} />
      <Notes lines={["チラシやSNS画像の制作料金は、ホームページと同時に作り、写真や原稿を共用する場合の目安です。"]} />
    </Container>
  </section>
);

const TimelineAndScope = () => (
  <>
    <section className="section pricing-section band" id="timeline">
      <Container>
        <SectionHead title="納期" lead="制作着手からの目安" />
        <ul>
          <li>HPスタートプラン：2〜3週間</li>
          <li>きほん揃えプラン：4〜5週間（印刷物到着まで）</li>
          <li>ぜんぶ揃えプラン：5〜7週間（印刷物到着まで）</li>
        </ul>
      </Container>
    </section>
    <section className="section pricing-section" id="scope">
      <Container>
        <SectionHead title="対応範囲" />
        <PricingTable label="制作プラン別の対応範囲" featured={2} columns={["項目", <>HPスタートプラン<br /><strong>39,800円</strong></>, <>きほん揃えプラン<br /><strong>98,000円</strong></>, <>ぜんぶ揃えプラン<br /><strong>149,800円</strong></>]} rows={[
        ["ホームページ", "1ページ", "最大5ページ", "最大10ページ"],
        [<>原稿作成<br /><small>ヒアリングをもとに作成</small></>, "◯", "◯", "◯"],
        ["既存の予約ページ・SNS・LINEへのリンク設置", "◯", "◯", "◯"],
        ["スマホ対応", "◯", "◯", "◯"],
        [<>A4チラシ制作<br /><small>デザイン・印刷1,000部・配送込み</small></>, "—", "◯", "◯"],
        ["Googleマップ初期整備", "—", "◯", "◯"],
        ["GA4基本設定", "—", "◯", "◯"],
        ["SNS投稿画像5点", "—", "—", "◯"],
        ["LINEリッチメニュー制作", "—", "—", "◯"],
        ["公開前の修正", "初稿後2回", "HPと販促物で各2回", "HPと販促物で各2回"],
        ["納期目安", "2〜3週間", "4〜5週間", "5〜7週間"],
        ["予約管理・業務アプリ連携", "オプション", "オプション", "オプション"],
        ]} />
        <Notes lines={["きほん揃えプラン・ぜんぶ揃えプランの納期目安は、印刷物到着までの期間です。", "SNS運用代行・広告運用は行っていません。"]} />
      </Container>
    </section>
  </>
);

const Compare = () => (
  <section className="section pricing-section" id="compare">
    <Container>
      <SectionHead title="買い切り・月額制・大手制作会社の違い" />
      <PricingTable label="他社サービスとの比較" featured={1} columns={["項目", <><strong>シシノテ</strong><br />（買い切り＋任意保守）</>, <>月額制サブスク型<br />（初期0円タイプ）</>, <>大手制作会社<br />（個別見積もり）</>]} rows={[
        [<><strong>初期費用</strong></>, <><strong>39,800円／98,000円／149,800円</strong>（定額）</>, <><strong>0円</strong></>, <><strong>30万円以上</strong>が多い</>],
        [<><strong>公開後の月額</strong></>, <><strong>シシノテ0円</strong> または 4,980円<br />（別途サイト維持の実費※）</>, "2,980円〜14,800円程度", "別途保守見積もり"],
        [<><strong>最低契約期間</strong></>, <><strong>なし（解約金0円）</strong></>, "12か月等の定めが多い", "契約による"],
        [<><strong>2年間の総額目安</strong></>, <><strong>63,800〜75,800円</strong>（HPスタート・自社管理。ドメイン実費別※）</>, "約7.2万〜12.0万円程度", "30万円以上＋運用費"],
        [<><strong>3年目以降の維持費</strong></>, <><strong>シシノテ0円＋サイト維持の実費のみ</strong><br />（Wix年約1.2〜1.8万円目安＋ドメイン実費※）</>, <>月額継続が多い<br />（買取可のサービスもあり）</>, "保守費継続または都度見積"],
        [<><strong>ドメイン・権限</strong></>, <><strong>最初からお店名義・権限引き渡し</strong></>, "サービスにより異なる", "制作会社管理の場合あり"],
        [<><strong>素材準備・店舗特化</strong></>, <><strong>原稿作成込み／店舗予約特化</strong></>, "プランによる／汎用構成中心", "別途オプションが多い／大規模向け"],
      ]} />
      <Notes lines={[
        "※シシノテのWix実費は標準「ライト」プラン目安（月1,000〜1,500円程度。ドメイン実費は別途）による概算です。",
        "※他社サービスの条件・買取可否・価格は各社ごとに異なります。最新条件をご確認のうえお選びください。",
      ]} />
    </Container>
  </section>
);

const selectSubsidyConsultation = () => window.dispatchEvent(new Event("subsidy-consultation"));

const SubsidyTeaser = () => (
  <section className="section pricing-section band" id="subsidy-teaser">
    <Container>
      <SectionHead title="補助金を使う場合のお見積もり相談" />
      <p className="table-context">制作総額の例は、きほん揃えプラン98,000円（税込）です。A4チラシのデザイン・印刷1,000部・配送を含みます。</p>
      <aside className="subsidy-notice" aria-labelledby="subsidy-notice-title">
        <h3 id="subsidy-notice-title">補助金ご利用時のご注意</h3>
        <ul>
          <li>小規模事業者持続化補助金には審査があり、不採択や減額の場合があります。対象経費や税区分により補助額が変わります。</li>
          <li>HP単独での申請はできません。補助対象となる配布用チラシなどと組み合わせて申請します。</li>
          <li>契約・発注は交付決定通知を受け取ってから。事業期間内に全額をお支払いいただき、実績報告・額の確定・請求を経て補助金が入金されます。</li>
        </ul>
      </aside>
      <div className="section-action">
        <Button href="#contact" onClick={selectSubsidyConsultation}>お見積もりを相談する</Button>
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
        ["Q. 保守プラン（4,980円）から途中でシシノテ月額0円に変えられますか？", "A. はい、いつでも変更可能です。最低契約期間・解約金はなく、当月末までのご連絡で翌月停止（日割りなし）。保守の更新は文章・写真の差し替えを月5回まで行います。シシノテ側のサイトの管理権限を外してお店へ完全返還します。"],
        ["Q. 文章や写真が揃っていなくても大丈夫ですか？", "A. 原稿はこちらで作成します。お手元にある写真は制作に活用できます。"],
        ["Q. 修正は何回までできますか？", "A. HPスタートプランは初稿後2回です。きほん揃えプランとぜんぶ揃えプランは、HPと販促物で各2回です。"],
        ["Q. 途中キャンセルや確認が止まった場合の規定はありますか？", "A. 進行段階に応じた規定があります（構成着手後50%／実装着手後80%／テスト公開後100%、30日以上ご連絡がない場合は一時中断）。ご契約前に書面でご案内します。"],
      ]} />
    </Container>
    <ContactForm />
  </section>
);
