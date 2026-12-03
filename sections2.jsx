// シシノテ — 料金・制作事例・無料相談

const Plans = () => (
  <section className="section pricing-section band" id="plans">
    <Container>
      <h2 className="section-title" id="plans-title">制作プラン（買い切り・初回のみ）</h2>
      <p>お店の目的や今の集客状況に合わせて、2つの定額プランとカスタム制作をご用意しています。シシノテのホームページは、世界的に利用されている制作プラットフォーム<strong>「Wix（ウィックス）」</strong>を使い、<strong>お店専用のWixアカウント上で制作</strong>します。公開後はご自身で文字や写真を差し替えることもでき、ドメインも最初からお店名義なので安心です。表示価格はすべて税込です。</p>
      <p className="pricing-notes">※公開後のサイト維持には、Wixの有料プラン料金（標準「ライト」プラン目安：月1,000〜1,500円程度）や独自ドメイン費用などの実費が別途かかります（お店からWix等へ直接お支払い）。</p>
      <p className="pricing-scroll-hint">横にスクロールできます →</p>
      <div className="pricing-table-wrap" role="region" aria-labelledby="plans-title" tabIndex={0}>
        <table className="pricing-table">
          <thead>
            <tr>
              <th scope="col">項目</th>
              <th scope="col">ライトプラン<br />（1店舗・1ページ）</th>
              <th scope="col" className="pricing-featured">集客・MEOスタンダード<br /><span className="pricing-badge">おすすめ</span></th>
              <th scope="col">カスタム制作<br />（個別見積もり）</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <th scope="row"><strong>制作費（税込）</strong></th>
              <td><strong>59,800円</strong></td>
              <td className="pricing-featured"><strong>98,000円</strong></td>
              <td><strong>120,000円〜</strong><br />（事前見積もり）</td>
            </tr>
            <tr>
              <th scope="row"><strong>お支払い条件</strong></th>
              <td>着手時50%・公開前50%</td>
              <td className="pricing-featured">着手時50%・公開前50%</td>
              <td>案件ごとに事前提示</td>
            </tr>
            <tr>
              <th scope="row"><strong>こんなお店におすすめ</strong></th>
              <td>予約サイトやLINEがすでにあって、お店の基本情報をきれいに1ページへまとめたい1店舗</td>
              <td className="pricing-featured">Googleマップ検索やSNSからの新規予約・来店もしっかり増やしたい既存店</td>
              <td>複数ページ構成、ブログ・お知らせ更新機能、複数店舗、予約・業務システム連携など</td>
            </tr>
            <tr>
              <th scope="row"><strong>制作プラットフォーム</strong></th>
              <td>Wix（お店専用アカウント上で制作）</td>
              <td className="pricing-featured">Wix（お店専用アカウント上で制作）</td>
              <td>Wix（ご要件により別途ご相談）</td>
            </tr>
            <tr>
              <th scope="row"><strong>ヒアリング・予約導線づくり</strong></th>
              <td>○</td>
              <td className="pricing-featured">○</td>
              <td>○</td>
            </tr>
            <tr>
              <th scope="row"><strong>文章のたたき台作成</strong></th>
              <td>○</td>
              <td className="pricing-featured">○</td>
              <td>○</td>
            </tr>
            <tr>
              <th scope="row"><strong>スマホ写真補正＋撮影のコツ案内</strong></th>
              <td>5枚まで</td>
              <td className="pricing-featured"><strong>10枚まで</strong></td>
              <td>ご要件に応じて</td>
            </tr>
            <tr>
              <th scope="row"><strong>既存予約先（予約サイト・LINE等）へのリンク設置</strong></th>
              <td>○</td>
              <td className="pricing-featured">○</td>
              <td>○</td>
            </tr>
            <tr>
              <th scope="row"><strong>スマホ対応・検索基本設定・SNS共有表示設定</strong></th>
              <td>○</td>
              <td className="pricing-featured">○</td>
              <td>○</td>
            </tr>
            <tr>
              <th scope="row"><strong>修正回数（まとめ出し）</strong></th>
              <td>2回<br />（構成確認1回・完成確認1回）</td>
              <td className="pricing-featured">2回<br />（構成確認1回・完成確認1回）</td>
              <td>事前提示</td>
            </tr>
            <tr>
              <th scope="row"><strong>Wix・独自ドメイン初期設定サポート</strong></th>
              <td>○</td>
              <td className="pricing-featured">○</td>
              <td>○</td>
            </tr>
            <tr>
              <th scope="row"><strong>完済時のWix管理権限引き渡し（お店名義）</strong></th>
              <td>○</td>
              <td className="pricing-featured">○</td>
              <td>○</td>
            </tr>
            <tr>
              <th scope="row"><strong>Googleマップ対策（MEO）初期整備</strong></th>
              <td>−</td>
              <td className="pricing-featured"><strong>○（込み）</strong></td>
              <td>ご相談可</td>
            </tr>
            <tr>
              <th scope="row"><strong>SNS・LINE公式などの予約導線調整</strong></th>
              <td>−</td>
              <td className="pricing-featured"><strong>○（込み）</strong></td>
              <td>ご相談可</td>
            </tr>
            <tr>
              <th scope="row"><strong>アクセス・予約ボタン計測の初期設定</strong></th>
              <td>−</td>
              <td className="pricing-featured"><strong>○（込み）</strong></td>
              <td>ご相談可</td>
            </tr>
            <tr>
              <th scope="row"><strong>公開までの目安</strong></th>
              <td>素材・情報確定から<br /><strong>2〜3週間</strong></td>
              <td className="pricing-featured">素材・情報確定から<br /><strong>3週間</strong></td>
              <td>事前提示</td>
            </tr>
          </tbody>
        </table>
      </div>
      <div className="pricing-notes">
        <p>※シシノテのサイト制作は<strong>Wixを前提</strong>としており、お客様専用のWixアカウント上で制作します。ドメインも最初からお店名義で取得・接続します。</p>
        <p>※独自ドメイン（例：your-shop.com など）の接続とWix広告の非表示を行うため、公開後はWixの有料プラン料金・独自ドメイン費用などの実費が別途かかります（シシノテではなく、お店からWix等へ直接お支払いいただく費用です）。通常の店舗ホームページ構成であれば、最安有料プランの<strong>Wix「ライト」プラン（目安：月1,000〜1,500円程度）</strong>が基準となります。なお、Wix純正の予約機能やEC決済機能を利用したい場合は、上位プラン（「コア」等・目安：月2,000円台〜）が必要です（実際の料金はWixの契約期間・料金改定等により変動します）。</p>
        <p>※「完済時のWix管理権限引き渡し」は、自社管理プラン（シシノテ月額0円＋Wix実費のみ）をお選びの場合、公開後に管理権限を完全にお店へお渡しし、シシノテ側の権限を外す仕組みです。</p>
        <p>※「検索基本設定・SNS共有表示設定」は、店名や地域名で見つかりやすくする基本SEO設定、およびLINEやSNSでURLを送ったときに店舗写真と紹介文がきれいに表示されるOGP設定を含みます。</p>
        <p>※「アクセス・予約ボタン計測の初期設定」は、GA4等を用いて閲覧数や予約クリック数を把握できるようにする初期設定です。</p>
        <p>※ご契約前に必ずお見積りと対応範囲を明示し、ご納得いただいてから着手します。</p>
      </div>
      <div className="pricing-callout">
        <h3>どちらのプランで迷ったら？</h3>
        <ul>
          <li>「まずはお店の名刺代わりになる1ページを、ムダなく整えたい」→ <strong>ライトプラン（59,800円）</strong></li>
          <li>「Googleマップで見つけてもらう仕組みや、SNS・LINEからの予約の流れまで一度に整えたい」→ <strong>集客・MEOスタンダード（98,000円）</strong></li>
        </ul>
        <p>30分の無料相談で、お店の現状を見ながら最適なプランをご提案します。</p>
        <Button href="#contact">どちらが合うか無料で相談する</Button>
      </div>
    </Container>
  </section>
);

const Maintenance = () => (
  <section className="section pricing-section" id="maintenance">
    <Container>
      <h2 className="section-title" id="maintenance-title">公開後の運用・保守プラン（すべて任意・縛りなし）</h2>
      <p>ホームページを公開したあとの管理方法は、3つから自由に選べます。シシノテはお店のWixアカウント上で制作するため、<strong>公開後に管理権限をお店へ完全にお渡しすれば、当社への月額費用は0円にできます。毎月かかるのはWixのプラン料金（実費）だけ</strong>で、お店ご自身で文字や写真を編集できます。「まずはおまかせ保守で更新も管理も任せて、落ち着いたらシシノテ月額0円＋Wix実費のみに切り替える」ことも可能です。最低契約期間や解約金は一切ありません。</p>
      <p className="pricing-notes">※公開後のサイト維持には、Wixの有料プラン料金（標準「ライト」プラン目安：月1,000〜1,500円程度）や独自ドメイン費用などの実費が別途かかります（お店からWix等へ直接お支払い）。</p>
      <p className="pricing-scroll-hint">横にスクロールできます →</p>
      <div className="pricing-table-wrap" role="region" aria-labelledby="maintenance-title" tabIndex={0}>
        <table className="pricing-table">
          <thead>
            <tr>
              <th scope="col">項目</th>
              <th scope="col">自社管理プラン</th>
              <th scope="col" className="pricing-featured">おまかせ保守・更新<br /><span className="pricing-badge">人気</span></th>
              <th scope="col">集客改善サポート</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <th scope="row"><strong>月額費用（税込）</strong><br />（シシノテへのお支払い）</th>
              <td><strong>0円</strong> ※1</td>
              <td className="pricing-featured"><strong>4,980円</strong> ※1</td>
              <td><strong>14,800円</strong> ※1</td>
            </tr>
            <tr>
              <th scope="row"><strong>Wix管理権限の扱い</strong></th>
              <td><strong>お店側へ完全に引き渡し</strong><br />（公開後にシシノテ側の権限を外します）</td>
              <td className="pricing-featured"><strong>シシノテへ権限をお預け</strong><br />（権限をお預かりしたまま更新・管理を代行）</td>
              <td><strong>シシノテへ権限をお預け</strong><br />（おまかせ保守・更新と同等）</td>
            </tr>
            <tr>
              <th scope="row"><strong>Wix有料プラン・ドメインの実費</strong></th>
              <td>お店からWix等へ直接お支払い<br />（標準「ライト」プラン目安：<strong>月1,000〜1,500円程度</strong>）※1<br />※ドメインは最初からお店名義</td>
              <td className="pricing-featured">お店からWix等へ直接お支払い<br />（標準「ライト」プラン目安：<strong>月1,000〜1,500円程度</strong>）※1<br />※ドメインは最初からお店名義</td>
              <td>おまかせ保守・更新と同等</td>
            </tr>
            <tr>
              <th scope="row"><strong>表示確認・設定管理・お困りごと相談</strong></th>
              <td>お客様管理<br />（Wix標準の自動保存・履歴復元を利用可能）</td>
              <td className="pricing-featured"><strong>含む</strong><br />（表示確認・Wix設定管理・操作や不具合の相談／平日営業時間内対応・ベストエフォート）</td>
              <td><strong>含む</strong><br />（おまかせ保守・更新と同等）</td>
            </tr>
            <tr>
              <th scope="row"><strong>文章・写真の差し替え</strong></th>
              <td><strong>ご自身でWixから自由に編集OK</strong><br />（シシノテへ依頼する場合はスポット定価 <strong>3,300円〜／回</strong>）</td>
              <td className="pricing-featured"><strong>シシノテが月2回まで代行（無料）</strong><br />（合計作業30分目安・翌月繰越なし／超過分はスポット定価）</td>
              <td><strong>シシノテが月2回まで代行（無料）</strong><br />（合計作業30分目安・翌月繰越なし／超過分はスポット定価）</td>
            </tr>
            <tr>
              <th scope="row"><strong>アクセス確認・集客改善</strong></th>
              <td>対象外</td>
              <td className="pricing-featured">対象外</td>
              <td><strong>月1回の簡易レポート＋導線改善1件</strong><br />（作業60分目安）※2</td>
            </tr>
            <tr>
              <th scope="row"><strong>最低利用期間・解約金</strong></th>
              <td><strong>なし</strong></td>
              <td className="pricing-featured"><strong>なし</strong><br />（当月末までのご連絡で翌月停止・日割りなし）</td>
              <td><strong>なし</strong><br />（当月末までのご連絡で翌月停止・日割りなし）</td>
            </tr>
            <tr>
              <th scope="row"><strong>解約・終了時の扱い</strong></th>
              <td>公開・お支払い完了時に<br />管理権限をお店へ完全引き渡し済み</td>
              <td className="pricing-featured"><strong>シシノテ側の権限を外してお店へ完全返還</strong><br />（お店名義のWixアカウント・ドメインのまま継続利用OK）</td>
              <td>おまかせ保守・更新と同等</td>
            </tr>
          </tbody>
        </table>
      </div>
      <div className="pricing-notes">
        <p>※1 <strong>シシノテへの月額費用は0円（または各保守料金）となり、毎月別途かかるのはWixのプラン料金・独自ドメイン費用などの実費のみです</strong>（どの保守プランでも、お店からWix等へ直接お支払い）。通常の店舗サイトであれば、独自ドメイン接続・Wix広告非表示を満たす最安有料プランの<strong>Wix「ライト」プラン（目安：月1,000〜1,500円程度）</strong>が基準となります。Wix純正の予約機能やEC決済を利用する場合は、上位プラン（「コア」等・目安：月2,000円台〜）が必要です（実際の料金はWixの契約期間や料金改定等により変動します）。アカウント作成・初期設定の図解手順書とオンライン設定サポートは制作費に含まれていますので、初めての方もご安心ください。</p>
        <p>※2 集客改善サポートでは、アクセス状況とGoogleビジネスプロフィール（Googleマップ）の簡易レポート共有に加え、予約ボタン配置や案内文などの改善を月1件行います。</p>
      </div>
      <div className="pricing-subsection">
        <h3 id="spot-title">シシノテ月額0円でも安心。「自分で直せる＋必要なときだけ頼める」スポット更新の定価表</h3>
        <p>自社管理プラン（シシノテ月額0円＋Wix実費のみ）では、Wixの管理画面からお店ご自身で文字や写真をいつでも無料で差し替えられます。「それでも忙しくて時間がない」「レイアウトを崩さずにプロへ任せたい」というときに、年に数回だけでも気兼ねなく頼めるよう、1回ごとの定額料金を公開しています。</p>
        <p className="pricing-scroll-hint">横にスクロールできます →</p>
        <div className="pricing-table-wrap" role="region" aria-labelledby="spot-title" tabIndex={0}>
          <table className="pricing-table">
            <thead><tr><th scope="col">作業内容</th><th scope="col">料金（税込）</th><th scope="col">具体例</th></tr></thead>
            <tbody>
              <tr>
                <th scope="row"><strong>軽微な文字・情報の修正</strong></th>
                <td><strong>3,300円／回</strong></td>
                <td>営業時間・定休日の変更、料金表の数字変更、お知らせ文の差し替え など</td>
              </tr>
              <tr>
                <th scope="row"><strong>写真の差し替え・メニュー枠の追加</strong></th>
                <td><strong>5,500円／回</strong></td>
                <td>店内・スタッフ写真の入れ替え、季節メニューや新しいコース枠の追加 など</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div className="pricing-notes">
          <p>※自社管理プラン（権限返還済み）からスポット更新をご依頼いただく際は、作業時のみ一時的にWixの編集権限をシシノテへ付与していただき、完了後に再度外していただく流れとなります。</p>
          <p>※上記を超える大幅なレイアウト変更やページ追加は、作業前に必ずお見積りを提示します。</p>
        </div>
      </div>
    </Container>
  </section>
);

const CostExamples = () => (
  <section className="section pricing-section band" id="cost-examples">
    <Container>
      <h2 className="section-title" id="cost-examples-title">お店に合わせた「よくある選び方」3パターン</h2>
      <p>「結局うちはトータルでいくらかかるの？」がすぐ分かるよう、代表的な3つの組み合わせをまとめました。</p>
      <div className="pricing-grid">
        <article className="pricing-card">
          <h3>パターンA：初期も毎月も、とにかく固定費を抑えたい</h3>
          <ul>
            <li><strong>組み合わせ</strong>：ライトプラン（59,800円）＋ 自社管理プラン（シシノテ月額0円）</li>
            <li><strong>初回費用</strong>：<strong>59,800円</strong>（税込）</li>
            <li><strong>公開後の月額</strong>：<strong>シシノテ月額0円＋Wix実費のみ</strong> ※（ご自身でWix編集OK／依頼時はスポット3,300円〜）</li>
            <li><strong>2年間の総額目安（Wix実費込み）</strong>：<strong>約8.8万円前後</strong> ※</li>
            <li><strong>向いているお店</strong>：更新頻度が少ない、または自分で文字・写真を直しながら毎月の固定費を最小限に抑えたい店舗</li>
          </ul>
        </article>
        <article className="pricing-card pricing-card-featured">
          <span className="pricing-badge">一番人気</span>
          <h3>パターンB：最初は丸投げ、落ち着いたらシシノテ月額0円に切り替えたい</h3>
          <ul>
            <li><strong>組み合わせ</strong>：ライトプラン（59,800円）＋ おまかせ保守（月額4,980円）を6か月利用後、自社管理（シシノテ月額0円）へ切替</li>
            <li><strong>初回費用</strong>：<strong>59,800円</strong>（税込）</li>
            <li><strong>最初の6か月</strong>：<strong>シシノテ月額4,980円＋Wix実費</strong> ※（更新・管理代行＋月2回までの微調整込み）</li>
            <li><strong>7か月目以降</strong>：<strong>シシノテ月額0円＋Wix実費のみ</strong> ※（権限返還後はご自身で編集OK／必要なときだけスポット3,300円〜）</li>
            <li><strong>2年間の総額目安（Wix実費込み）</strong>：<strong>約11.8万円前後</strong> ※（スポット更新を年数回使った場合は約12〜13万円目安）</li>
            <li><strong>向いているお店</strong>：公開直後は修正を気軽に任せつつ、3年目以降の長い目で固定費を抑えたい店舗</li>
          </ul>
        </article>
        <article className="pricing-card">
          <h3>パターンC：GoogleマップやSNSからの新規予約をしっかり増やしたい</h3>
          <ul>
            <li><strong>組み合わせ</strong>：集客・MEOスタンダード（98,000円）＋ おまかせ保守（月額4,980円）</li>
            <li><strong>初回費用</strong>：<strong>98,000円</strong>（税込）</li>
            <li><strong>公開後の月額</strong>：<strong>シシノテ月額4,980円＋Wix実費</strong> ※（いつでもシシノテ月額0円＋Wix実費のみへ切替可）</li>
            <li><strong>向いているお店</strong>：Googleマップ対策やSNS・LINEからの予約導線まで一度に整え、季節ごとの写真や案内もこまめに更新したい店舗</li>
          </ul>
        </article>
      </div>
      <div className="pricing-notes">
        <p>※「Wix実費」は、独自ドメイン接続・Wix広告非表示を満たす最安有料プランのWix<strong>「ライト」プラン（目安：月1,000〜1,500円程度）</strong>を基準とした概算です（独自ドメイン費用等を含む実費・お店からWix等へ直接お支払い。Wixの契約期間や料金改定により変動するため目安となります）。Wix純正の予約機能やEC決済を利用する場合は、上位プラン（コア等・月2,000円台〜目安）が必要です。</p>
      </div>
    </Container>
  </section>
);

const CustomOptions = () => (
  <section className="section pricing-section" id="custom-options">
    <Container>
      <h2 className="section-title" id="custom-options-title">複数ページや撮影・システム連携も、成長に合わせて拡張できます</h2>
      <p>「最初から複数ページでしっかり作りたい」「公開後にお店が軌道に乗ったら機能を追加したい」といったご要望にも、事前見積もりで柔軟に対応しています。</p>
      <p className="pricing-scroll-hint">横にスクロールできます →</p>
      <div className="pricing-table-wrap" role="region" aria-labelledby="custom-options-title" tabIndex={0}>
        <table className="pricing-table">
          <thead>
            <tr>
              <th scope="col">オプション・カスタム項目</th>
              <th scope="col">料金目安（税込）</th>
              <th scope="col">内容の目安</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <th scope="row"><strong>WordPress（お知らせ・ブログ更新機能）導入</strong></th>
              <td><strong>+50,000円〜</strong></td>
              <td>お店側でブログやお知らせ記事を自由に投稿・更新できる仕組みを導入</td>
            </tr>
            <tr>
              <th scope="row"><strong>プロカメラマンによる出張撮影</strong></th>
              <td><strong>+50,000円〜</strong></td>
              <td>店舗へ伺い、外観・内観・施術や料理・スタッフ写真をまとめて撮影</td>
            </tr>
            <tr>
              <th scope="row"><strong>複数ページ構成・複数店舗対応</strong></th>
              <td><strong>事前見積もり</strong></td>
              <td>メニュー詳細ページ、採用ページ、スタッフ紹介ページ、2店舗目以降の追加など</td>
            </tr>
            <tr>
              <th scope="row"><strong>予約管理・業務アプリ連携（姉妹サービス bescode）</strong></th>
              <td><strong>事前見積もり</strong></td>
              <td>店舗独自の予約管理、顧客台帳、業務効率化ツールの連携・開発まで同じ窓口で対応</td>
            </tr>
          </tbody>
        </table>
      </div>
      <div className="pricing-notes">
        <p>※Googleマップ対策（MEO初期整備）およびSNS・LINE予約導線調整は「集客・MEOスタンダード（98,000円）」に含まれています。</p>
        <p>※いずれもご希望を伺ったうえで、ご契約前に総額のお見積りを書面でお出しします。</p>
      </div>
    </Container>
  </section>
);

const Compare = () => (
  <section className="section pricing-section band" id="compare">
    <Container>
      <h2 className="section-title" id="compare-title">なぜ「買い切り＋任意保守」なのか？ 月額サブスク型・大手制作会社との違い</h2>
      <p>ホームページ制作には大きく分けて3つの選び方があり、それぞれに向いているケースがあります。シシノテは、<strong>「高額な初期費用はかけにくいけれど、ずっと月額を払い続けるのも不安」「文章や写真から相談して、お店の予約につながるサイトを持ちたい」</strong>という小規模店舗のお声から生まれた仕組みです。違いを比べて、お店に無理のない選び方を見つけてみてください。</p>
      <p className="pricing-scroll-hint">横にスクロールできます →</p>
      <div className="pricing-table-wrap" role="region" aria-labelledby="compare-title" tabIndex={0}>
        <table className="pricing-table">
          <thead>
            <tr>
              <th scope="col">比較項目</th>
              <th scope="col" className="pricing-featured"><strong>シシノテ</strong><br />（買い切り＋任意保守）</th>
              <th scope="col">月額制サブスク型サービス<br />（初期0円・月額定額タイプ）</th>
              <th scope="col">大手制作会社<br />（個別見積もり）</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <th scope="row"><strong>初期費用（制作費）</strong></th>
              <td className="pricing-featured"><strong>59,800円／98,000円（税込）</strong><br />買い切り定額・見積り外の追加請求なし</td>
              <td><strong>0円</strong><br />（初期の出費を抑えて始めやすい）</td>
              <td>個別見積もり<br />（<strong>30万円以上することが多い</strong>）</td>
            </tr>
            <tr>
              <th scope="row"><strong>月額費用（公開後）</strong></th>
              <td className="pricing-featured"><strong>シシノテ月額0円（自社管理）</strong> または <strong>4,980円〜（任意）</strong><br />自社管理なら毎月かかるのは<strong>Wix実費のみ</strong> ※1／必要なときだけスポット更新（3,300円〜）も可</td>
              <td>2,980円〜14,800円（税込）程度<br />（利用中は毎月継続）</td>
              <td>別途見積もり<br />（保守契約や都度見積もりが一般的）</td>
            </tr>
            <tr>
              <th scope="row"><strong>最低契約期間・縛り</strong></th>
              <td className="pricing-featured"><strong>なし（解約金も0円）</strong><br />いつでもシシノテ月額0円＋Wix実費のみへ切り替えOK</td>
              <td>12か月など一定期間の定めがあることが多い<br />（24か月継続で買取0円等の仕組みもあり）</td>
              <td>契約内容により異なる<br />（保守契約に年単位の定めがある場合も）</td>
            </tr>
            <tr>
              <th scope="row"><strong>2年間（24か月）の総額イメージ</strong></th>
              <td className="pricing-featured"><strong>Wix実費込みの総額目安</strong> ※1<br />・ライト＋自社管理：<strong>約8.8万円前後</strong><br />（ライト制作59,800円＋Wix「ライト」プラン実費24か月分）<br />・ライト＋保守6か月後に0円切替：<strong>約11.8万円前後</strong><br />（スポット更新を使う場合は別途3,300円〜／回）</td>
              <td>ライト系：約71,520円<br />スタンダード系：約119,520円<br />（利用中は月額が継続）</td>
              <td>案件により大きく変動<br />（制作費30万円以上＋運用費となることが多い）</td>
            </tr>
            <tr>
              <th scope="row"><strong>3年目以降の維持費（長期コスト）</strong></th>
              <td className="pricing-featured"><strong>長く持つほど負担が軽い（自社管理の場合）</strong><br />シシノテへの支払い <strong>0円</strong>＋<strong>Wix実費のみ</strong>（月1,000〜1,500円程度目安／年約1.2〜1.8万円）で持ち続けられる ※1</td>
              <td><strong>月額2,980円〜14,800円程度が継続</strong><br />（年約3.6万〜17.8万円／長く続けるほど累積額が増えやすい ※一定期間後に買取・持ち出し可のサービスもあり）</td>
              <td><strong>保守契約を続ける場合は月額保守費が継続</strong><br />（自社管理に切り替える場合も、サーバー・ドメイン維持費や都度修正費が別途発生）</td>
            </tr>
            <tr>
              <th scope="row"><strong>ドメイン・管理権限の所有</strong></th>
              <td className="pricing-featured"><strong>ドメインもWixアカウントも最初からお店名義</strong><br />公開後（または保守終了時）は管理権限をお店へ完全引き渡し</td>
              <td>サービスにより異なる<br />（最初から顧客名義・一定期間後に持ち出し可のサービスもあり）</td>
              <td>自社名義で契約・納品されることが多い<br />（移管条件は事前確認が必要）</td>
            </tr>
            <tr>
              <th scope="row"><strong>素材・文章の準備</strong></th>
              <td className="pricing-featured"><strong>素材ゼロから制作費込みで対応</strong><br />ヒアリングから文章たたき台作成・スマホ写真補正・撮影のコツ案内までお任せ</td>
              <td>ヒアリングやテンプレート入力で進めやすい<br />（写真や原稿の用意範囲はプランにより異なる）</td>
              <td>プロによる取材・原稿作成・撮影まで依頼可能<br />（別途オプション費用になることが多い）</td>
            </tr>
            <tr>
              <th scope="row"><strong>店舗集客・構成の特長</strong></th>
              <td className="pricing-featured"><strong>小規模店舗に特化した構成</strong><br />予約・Googleマップ（MEO）・SNS導線まで見据えた設計／将来の業務システム拡張（bescode）も同窓口で対応</td>
              <td>幅広い業種に対応した汎用構成が中心<br />（店舗向けテンプレートを用意するサービスもあり）</td>
              <td>ブランド設計から大規模サイト・ロゴ・動画まで一括対応しやすい</td>
            </tr>
            <tr>
              <th scope="row"><strong>向いているお店</strong></th>
              <td className="pricing-featured"><strong>3年目以降も含め長期の固定費を抑え、縛りなく安心して持ち続けたい店舗／素材準備から任せて予約やGoogleマップ集客につながる専用サイトを持ちたい店舗</strong></td>
              <td>とにかく最初の出費を0円にして、短納期ですぐにサイトを持ちたいお店</td>
              <td>法人立ち上げ等でしっかり予算をかけて、大規模サイトや一括ブランディングを行いたい企業</td>
            </tr>
          </tbody>
        </table>
      </div>
      <div className="pricing-notes">
        <p>※1 シシノテの「Wix実費」は、独自ドメイン接続・Wix広告非表示を満たす最安有料プランのWix<strong>「ライト」プラン（目安：月1,000〜1,500円程度）</strong>を基準とした概算です（独自ドメイン費用等を含む実費・お店からWix等へ直接お支払い）。実際の料金はWixの契約期間や料金改定等により変動するため目安となります。なお、Wix純正の予約機能やEC決済を利用する場合は上位プラン（「コア」等・目安：月2,000円台〜）が必要です。</p>
      </div>
      <div className="pricing-callout">
        <p><strong>シシノテは「買い切りの安心感」と「3年目以降も負担が軽い長期設計」を両立しています。</strong>最初からお店名義のドメイン・買い切り定額・最低契約期間なしだからこそ、<strong>「公開直後は月4,980円でおまかせ → 落ち着いたらシシノテ月額0円＋Wix実費のみに切り替え」</strong>という柔軟な使い方ができます。3年目以降も当社への支払い0円＋Wix実費のみで持ち続けられるため、長く営業する店舗ほど総コストを抑えやすくなります。文章や写真が揃っていない段階から、予約・Googleマップ集客に特化した構成で制作できる点も特長です。</p>
        <p><em>※月額制サブスク型サービスの中にも、ドメインを最初からお客様名義で取得できるサービスや、最低契約期間後にデータを持ち出せるサービスがあります。また、大手制作会社の料金や条件は案件規模・会社ごとに異なります。各社の最新条件をご確認のうえ、お店に合った方法をお選びください。</em></p>
      </div>
    </Container>
  </section>
);

const SubsidyTeaser = () => (
  <section className="section pricing-section" id="subsidy-teaser">
    <Container>
      <h2 className="section-title" id="subsidy-teaser-title">「待てるなら補助金でHP＋チラシを一括整備」という選択肢もあります</h2>
      <p>「今すぐ2〜3週間で公開したい」方には上の<strong>買い切りプラン（59,800円／98,000円）</strong>がもっとも早く手軽です。一方で、「数か月待てるので、国の<strong>小規模事業者持続化補助金</strong>を活用して、ホームページと販促チラシ（さらに撮影や複数ページなど）をまとめて整えたい」というお店向けに、補助金対応セットもご用意しています。</p>
      <div className="pricing-grid pricing-grid-two">
        <article className="pricing-card">
          <h3>すぐ公開したい・手続きを省きたい方</h3>
          <p>→ <strong>通常買い切りプラン</strong>：<strong>59,800円／98,000円</strong>（税込・審査なし・最短2〜3週間で公開）</p>
        </article>
        <article className="pricing-card">
          <h3>補助金を使ってWeb＋チラシをまとめて整えたい方（次回公募向け）</h3>
          <p>→ <strong>持続化補助金対応セット（補助率2/3活用）</strong></p>
          <ul>
            <li>ライトHP＋A4チラシ1,000部（通常合計 税込103,800円）：採択時の自己負担目安 <strong>34,600円</strong>（免税・簡易課税）／<strong>40,891円</strong>（課税事業者）</li>
            <li>本格販路開拓カスタムセット（複数ページまたは撮影＋MEO＋チラシ等／通常合計 税込330,000円）：採択時の自己負担目安 <strong>110,000円</strong>（免税・簡易課税）／<strong>130,000円</strong>（課税事業者）</li>
            <li><em>※集客・MEOスタンダード＋チラシ1,000部（税込142,000円）の場合は、免税・簡易課税 47,334円／課税事業者 55,940円が目安です。</em></li>
          </ul>
        </article>
      </div>
      <aside className="subsidy-notice" aria-labelledby="subsidy-notice-title">
        <h3 id="subsidy-notice-title">【補助金ご利用時の重要なご注意】</h3>
        <ul>
          <li><strong>審査があり、採択は保証されません</strong>（不採択となる場合があります。不採択時は通常買い切りプランへの切替も可能です）。</li>
          <li><strong>交付決定前の契約・制作着手・お支払いは補助対象外です</strong>。正式なご契約・着手は事務局の「交付決定通知書」が届いた後に行います。</li>
          <li><strong>補助金は後払いです</strong>。先に税込全額をお支払いいただき、実績報告と確定検査の完了後に補助金が入金されます。</li>
          <li><strong>ホームページ単独では申請できません</strong>。チラシ制作（広報費）など他の対象経費と組み合わせた販路開拓計画が必要です。</li>
          <li>免税・簡易課税・3割特例と本則課税事業者で補助額・自己負担目安が異なります。正確な課税区分は税理士または商工会議所・商工会へご確認ください。</li>
          <li>制度ルールに基づき、値引きや払い戻し等は一切行いません。また申請書の作成・提出代行は行っていません（経費区分分け見積書・仕様説明資料をご用意し、商工会議所・商工会または行政書士をご案内します）。</li>
          <li>現在、次回公募（第21回以降）に向けた事前相談・無料見積もりを受け付けています。要件は公募回により変更される場合があります。</li>
        </ul>
      </aside>
      <a className="button primary" href="#contact" onClick={() => window.dispatchEvent(new Event("subsidy-consultation"))}>
        次回公募に向けた補助金セットの事前相談をする
      </a>
    </Container>
  </section>
);

// ========================================================================
// PORTFOLIO — tabbed gallery by industry
// ========================================================================
const PORTFOLIO_DATA = {
  all: [],
  clinic: [
    { img: "assets/portfolio/clinic-fv.png", tags: ["歯科", "新規開業"], name: "青葉デンタルクリニック", desc: "初診導線と予約ボタンを整理し、土曜診療の相談につながりやすい構成例。", url: "demos/clinic/" },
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
    <section className="section band" id="proof">
      <Container>
        <SectionHead
          center
          eyebrow="SAMPLE DESIGNS"
          title={<>業種別・<span className="accent">制作イメージ</span></>}
        />
        <div className="tabs">
          {tabs.map(t => (
            <button
              key={t.key}
              type="button"
              className={`tab${tab === t.key ? " active" : ""}`}
              onClick={() => setTab(t.key)}
            >
              {t.label}
            </button>
          ))}
        </div>
        <div className="portfolio-grid">
          {items.map((it, i) => (
            <a key={i} className="portfolio-item" href={it.url} aria-label={`${it.name}のデモページを見る`}>
              <div className="portfolio-img"><img src={it.img} alt={it.name} /></div>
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

// ========================================================================
// FLOW
// ========================================================================
const Flow = () => (
  <section className="section band" id="flow">
    <Container>
      <SectionHead
        center
        eyebrow="FLOW"
        title={<>無料相談から<span className="accent">公開まで</span>の流れ</>}
        lead="お客様にお願いするのは、ヒアリングと2回のご確認だけです。残りの作業はすべてシシノテで進めます。"
      />
      <ol className="flow-list">
        <li>
          <span className="step-num">STEP 01</span>
          <span className="duration">当日〜翌営業日</span>
          <h3>無料相談</h3>
          <p>業種や必要なページ、素材の状況をお伺いし、概算費用と進め方をお伝えします。</p>
        </li>
        <li>
          <span className="step-num">STEP 02</span>
          <span className="duration">2〜3日</span>
          <h3>構成提案</h3>
          <p>誰に何を伝えるかを整理し、ページ構成・予約導線・必要な素材リストを決定します。</p>
        </li>
        <li>
          <span className="step-num">STEP 03</span>
          <span className="duration">1〜2週間</span>
          <h3>制作・仕上げ</h3>
          <p>お預かりしたスマホ写真と箇条書きをWebサイト向けに仕上げ、デザイン・コピー制作・公開設定まで進めます。</p>
        </li>
        <li>
          <span className="step-num">STEP 04</span>
          <span className="duration">公開後</span>
          <h3>公開・改善</h3>
          <p>公開時の動作確認を行い、次に見直すとよいポイントをご提案します。</p>
        </li>
      </ol>
    </Container>
  </section>
);

// ========================================================================
// FAQ
// ========================================================================
const FAQ = () => (
  <section className="section pricing-section" id="faq">
    <Container>
      <h2 className="section-title" id="faq-title">料金・ご契約のよくある質問</h2>
      <div className="faq-grid">
        <details>
          <summary>Q1. 本当に表示価格以外の追加費用はかかりませんか？</summary>
          <p>A. ご契約前にお渡しするお見積りに含まれる範囲では、シシノテからの追加請求は一切ありません。なお、独自ドメインの接続とWix広告の非表示を行うため、公開後はお店からWix等へ直接お支払いいただく実費が別途かかります。通常の店舗サイトであれば、最安有料プランの<strong>Wix「ライト」プラン（目安：月1,000〜1,500円程度）</strong>が基準です。Wix純正の予約機能やEC決済機能を使いたい場合は、上位プラン（「コア」等・目安：月2,000円台〜）が必要になります。自社管理プランを選べば<strong>当社への月額費用は0円となり、毎月かかるのはWixのプラン料金（実費）だけ</strong>です。目安やお手続き方法はご契約前に分かりやすくご案内します。</p>
        </details>
        <details>
          <summary>Q2. 支払い方法と支払うタイミングを教えてください。</summary>
          <p>A. 通常の買い切りプランは<strong>「着手時50%・公開前50%」の2回払い</strong>です。公開前に仕上がりをご確認いただき、残金のお支払い完了後に本番公開となります（自社管理プランの場合は、あわせてWixの管理権限をお店へ完全にお渡しし、シシノテ側の権限を外します）。（※持続化補助金セットの場合は、交付決定後に契約・納品し、補助事業期間内に全額お支払いいただく専用ルールとなります）</p>
        </details>
        <details>
          <summary>Q3. 文章やいい写真がまだ用意できていないのですが、頼めますか？</summary>
          <p>A. はい、大丈夫です。30〜60分ほどのヒアリングでお店の強みを伺い、文章のたたき台はシシノテで作成します。写真も「この角度でスマホで撮ってください」という撮影指示書をお渡しし、いただいたスマホ写真の明るさ・色味補正（ライト5枚／スタンダード10枚まで）まで制作費に含めています。</p>
        </details>
        <details>
          <summary>Q4. 公開後の管理はどうなりますか？ お店側で文字や写真を直すこともできますか？</summary>
          <p>A. シシノテのホームページは<strong>お店専用のWixアカウント上</strong>で制作します。「自社管理プラン（シシノテ月額0円＋Wix実費のみ）」をお選びいただくと、公開後にWixアカウントの管理権限をお店へ完全にお渡しし、シシノテ側の権限を外すため、当社への月額費用をかけずにご自身で文字や写真を自由に差し替えられます。「操作に不安がある」「忙しくて更新まで手が回らない」という方は、権限をお預かりしたまま更新・管理を代行する「おまかせ保守（月額4,980円）」や、必要なときだけ頼めるスポット更新（3,300円〜／回）をご利用いただけます。</p>
        </details>
        <details>
          <summary>Q5. 「おまかせ保守（4,980円）」に入ってから、あとでシシノテへの月額費用を0円に変えられますか？</summary>
          <p>A. はい、いつでも変更できます。最低契約期間も解約金もありません。当月末までにご連絡いただければ翌月から停止（日割りなし）となり、シシノテ側のWix管理権限を外してお店へ完全に返還します。切り替え後は<strong>当社への月額費用は0円となり、毎月かかるのはWixのプラン料金（標準「ライト」プラン目安：月1,000〜1,500円程度）などの実費だけ</strong>で、お店名義のドメイン・Wixアカウントのまま継続してホームページをご利用いただけます。</p>
        </details>
        <details>
          <summary>Q6. 途中で修正したいところが出た場合はどうなりますか？</summary>
          <p>A. 制作工程の中で<strong>計2回（構成・文章の確認時に1回、テスト画面の確認時に1回）</strong>の修正が料金に含まれています。それぞれ修正点をまとめてお伝えいただく形で進めるため、手戻りなくスムーズに公開できます。</p>
        </details>
        <details>
          <summary>Q7. 制作の途中でキャンセルになった場合や、忙しくて確認が止まった場合はどうなりますか？</summary>
          <p>A. 制作の進行段階に応じた明確な規定を設けています（ヒアリング・構成着手後は50%、実装着手後は80%、テスト公開後は100%）。また、素材ご提出やご確認のご連絡が30日以上空いた場合は一時中断扱いとなります。ご契約前に必ず書面でご説明しますのでご安心ください。</p>
        </details>
        <details>
          <summary>Q8. 今すぐではなく、まずは相談だけでも大丈夫ですか？</summary>
          <p>A. もちろんです。無料相談では、現在のお店のGoogleマップやSNS・予約ページの状況を見ながら改善ポイントをお伝えします。その場で契約を迫ることはありませんので、お気軽にご相談ください。</p>
        </details>
      </div>
    </Container>
  </section>
);

// ========================================================================
// CONTACT
// ========================================================================
const ContactForm = () => {
  const [topic, setTopic] = React.useState("まだ決まっていない");
  const [busy, setBusy] = React.useState(false);
  const [status, setStatus] = React.useState({ state: "", msg: "" });

  React.useEffect(() => {
    const selectSubsidy = () => setTopic("補助金セット事前相談");
    window.addEventListener("subsidy-consultation", selectSubsidy);
    return () => window.removeEventListener("subsidy-consultation", selectSubsidy);
  }, []);

  const submit = async (e) => {
    e.preventDefault();
    const form = e.currentTarget;
    const formData = new FormData(form);
    const email = String(formData.get("email") || "").trim();
    const emailConfirm = String(formData.get("emailConfirm") || "").trim();
    const selectedTopic = String(formData.get("topic") || "").trim();
    const freeMessage = String(formData.get("messageBody") || "").trim();

    if (email !== emailConfirm) {
      setStatus({ state: "error", msg: "メールアドレスが一致していません。確認用メールアドレスを見直してください。" });
      return;
    }

    const payload = {
      organization: String(formData.get("organization") || "").trim(),
      name: String(formData.get("name") || "").trim(),
      email,
      emailConfirm,
      phone: String(formData.get("phone") || "").trim(),
      websiteUrl: String(formData.get("websiteUrl") || "").trim(),
      message: [
        selectedTopic && `ご希望のご相談内容: ${selectedTopic}`,
        freeMessage && `詳細:\n${freeMessage}`
      ].filter(Boolean).join("\n\n")
    };

    setBusy(true);
    setStatus({ state: "", msg: "送信中です。少しだけお待ちください。" });

    try {
      const response = await fetch(new URL("/api/contact", window.location.href).href, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify(payload)
      });
      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        throw new Error(data.message || "送信に失敗しました。時間をおいて再度お試しください。");
      }

      form.reset();
      window.location.assign("thanks.html");
    } catch (error) {
      setStatus({
        state: "error",
        msg: error instanceof Error ? error.message : "送信に失敗しました。時間をおいて再度お試しください。"
      });
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="section contact" id="contact">
      <Container className="contact-layout">
        <div>
          <h2 className="section-title">まずは30分の無料相談で、お店の「予約導線」を一緒にチェックしませんか？</h2>
          <p>「ライトとスタンダードのどちらが合うか」「うちの業種ならどんな1ページになるか」を、オンライン（30分）で分かりやすく整理します。無理な売り込みや、ご納得のないご契約は一切行いません。</p>
          <ol className="contact-perks">
            <li><strong>お店の現状かんたん診断</strong>：Googleマップ・SNS・現在の予約ページを見て、予約を増やす改善ポイントを3点お伝えします</li>
            <li><strong>1ページ構成ラフのご提示</strong>：お店に合わせたページ構成のたたき台（簡易ワイヤー）をご相談時にお見せします</li>
            <li><strong>総額の明朗お見積り</strong>：初期費用・公開後の月額・外部実費の目安まで、すべて事前にクリアにお伝えします</li>
          </ol>
          <p>オンライン対応（スマホからでも参加OK）／業種別モデルサイト（美容室・飲食・ジム）もご案内しています</p>
        </div>
        <form className="contact-form" onSubmit={submit}>
          <input type="text" name="_gotcha" tabIndex="-1" autoComplete="off" aria-hidden="true" hidden />
          <label>
            <span className="field-label">店舗名・法人名</span>
            <span className="field-required">必須</span>
            <input type="text" name="organization" autoComplete="organization" required />
          </label>
          <label>
            <span className="field-label">お名前</span>
            <span className="field-required">必須</span>
            <input type="text" name="name" autoComplete="name" required />
          </label>
          <label>
            <span className="field-label">メールアドレス</span>
            <span className="field-required">必須</span>
            <input type="email" name="email" autoComplete="email" inputMode="email" required />
          </label>
          <label>
            <span className="field-label">メールアドレス確認</span>
            <span className="field-required">必須</span>
            <input type="email" name="emailConfirm" autoComplete="email" inputMode="email" required />
          </label>
          <label>
            <span className="field-label">電話番号</span>
            <input type="tel" name="phone" autoComplete="tel" inputMode="tel" />
          </label>
          <label>
            <span className="field-label">既存WEBサイト・SNSのURL等</span>
            <input type="url" name="websiteUrl" placeholder="https://" inputMode="url" />
          </label>
          <label>
            <span className="field-label">ご希望のご相談内容</span>
            <select name="topic" value={topic} onChange={(event) => setTopic(event.target.value)}>
              <option>まだ決まっていない</option>
              <option>ライトプラン 59,800円</option>
              <option>集客・MEOスタンダード 98,000円</option>
              <option>カスタム制作</option>
              <option>補助金セット事前相談</option>
            </select>
          </label>
          <label>
            <span className="field-label">ご相談内容（任意）</span>
            <textarea name="messageBody" rows="4" placeholder="業種・店舗エリア・現状のWeb有無など、わかる範囲でお書きください。" />
          </label>
          <p className="form-status" data-state={status.state} aria-live="polite">{status.msg}</p>
          <Button type="submit" variant="primary" full disabled={busy}>
            {busy ? "送信中..." : "30分の無料相談を予約する（無料）"}
          </Button>
          <p style={{ margin: 0, fontSize: 11, color: "var(--muted)", fontWeight: 700, textAlign: "center" }}>
            送信いただいた情報は、ご相談対応のみに利用します。
          </p>
        </form>
      </Container>
    </section>
  );
};

// ========================================================================
// FOOTER
// ========================================================================
const Footer = () => (
  <>
    <nav className="container pricing-legal-links" aria-label="ご利用に関するご案内">
      <a href="terms.html#disclosure">特定商取引法に基づく表記</a>
      <a href="terms.html#privacy">プライバシーポリシー</a>
      <a href="terms.html#cancellation">ご利用規約・キャンセル規定</a>
    </nav>
    <footer className="site-footer">
      <div className="container footer-inner">
        <a className="brand" href="#top">
          <img src="assets/shishinote-logo-mark.png" alt="" style={{ width: 36, height: 36 }} />
          <span>シシノテ</span>
        </a>
        <p>写真も原稿も、まるっと任せるWeb制作。</p>
        <small className="footer-copy">© 2026 シシノテ</small>
      </div>
    </footer>
  </>
);

// ========================================================================
// STICKY MOBILE CTA
// ========================================================================
const StickyCTA = () => (
  <div className="sticky-cta">
    <Button variant="secondary" href="#cost-examples">費用イメージ</Button>
    <Button variant="primary" href="#contact">30分の無料相談を予約する（無料）</Button>
  </div>
);

window.Plans = Plans;
window.Maintenance = Maintenance;
window.CostExamples = CostExamples;
window.CustomOptions = CustomOptions;
window.SubsidyTeaser = SubsidyTeaser;
window.Compare = Compare;
window.Portfolio = Portfolio;
window.Flow = Flow;
window.FAQ = FAQ;
window.ContactForm = ContactForm;
window.Footer = Footer;
window.StickyCTA = StickyCTA;
