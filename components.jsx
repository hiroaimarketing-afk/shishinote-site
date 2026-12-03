// シシノテ LP v2 — Components
// Babel transpiles this; exports go on window for cross-script sharing.

// ========================================================================
// SHARED PRIMITIVES
// ========================================================================
const Container = ({ children, className = "" }) => (
  <div className={`container ${className}`}>{children}</div>
);

const Eyebrow = ({ children }) => <p className="eyebrow">{children}</p>;

const SectionHead = ({ eyebrow, title, lead, center, dark }) => (
  <div className={`section-head${center ? " center" : ""}${dark ? " dark" : ""}`}>
    {eyebrow && <Eyebrow>{eyebrow}</Eyebrow>}
    {title && <h2 className="section-title">{title}</h2>}
    {lead && <p>{lead}</p>}
  </div>
);

const Button = ({ children, variant = "primary", href = "#", onClick, type, disabled, large, full, className = "" }) => {
  const cls = `button ${variant} ${large ? "large" : ""} ${full ? "full" : ""} ${className}`;
  if (type === "submit" || onClick) {
    return (
      <button className={cls} type={type || "button"} onClick={onClick} disabled={disabled}>
        {children}
      </button>
    );
  }
  return <a className={cls} href={href}>{children}</a>;
};

// ========================================================================
// HEADER
// ========================================================================
const Header = () => {
  const [open, setOpen] = React.useState(false);
  return (
    <header className="site-header">
      <a className="brand" href="#top" aria-label="シシノテ トップへ">
        <img className="brand-logo-full" src="assets/shishinote-logo-full.png" alt="シシノテ" />
      </a>
      <button className="nav-toggle" type="button" aria-expanded={open} onClick={() => setOpen(v => !v)}>
        <svg width="18" height="14" viewBox="0 0 18 14" fill="none" xmlns="http://www.w3.org/2000/svg">
          <rect width="18" height="2" rx="1" fill="#111827"/>
          <rect y="6" width="18" height="2" rx="1" fill="#111827"/>
          <rect y="12" width="18" height="2" rx="1" fill="#111827"/>
        </svg>
      </button>
      <nav className={`site-nav${open ? " is-open" : ""}`} aria-label="主要メニュー">
        <a href="#why" onClick={() => setOpen(false)}>選ばれる理由</a>
        <a href="#proof" onClick={() => setOpen(false)}>制作イメージ</a>
        <a href="#plans" onClick={() => setOpen(false)}>料金</a>
        <a href="#cost-examples" onClick={() => setOpen(false)}>費用イメージ</a>
        <a href="#flow" onClick={() => setOpen(false)}>制作の流れ</a>
        <a href="#faq" onClick={() => setOpen(false)}>FAQ</a>
      </nav>
      <a href="#contact" className="header-cta">無料相談</a>
    </header>
  );
};

const Hero = () => (
  <section className="pricing-hero" id="top">
    <Container>
      <nav className="pricing-breadcrumb" aria-label="パンくずリスト"><a href="./">ホーム</a> ＞ 料金プラン</nav>
      <h1>買い切り59,800円から。公開後のシシノテ月額費用は「0円」にもできる明朗料金。</h1>
      <p>シシノテは、美容室・飲食店・ジムなど小規模店舗のためのホームページ制作サービスです。文章や写真がまだ揃っていなくても、ヒアリングから原稿作成・写真補正・予約導線づくりまでまとめて対応。公開後、<strong>当社への月額費用は0円にでき、毎月かかるのはWixのプラン料金（実費）だけ</strong>に抑えられます。あとから高額な追加請求や、やめられない長期契約はありません。</p>
      <div className="pricing-grid pricing-grid-two">
        <div className="pricing-card">
          <p><strong>制作費（買い切り・初回のみ）</strong></p>
          <p className="pricing-amount"><strong>59,800円〜</strong>（税込）</p>
          <p>1店舗・1ページ完結／おすすめ「集客・MEOスタンダード」は <strong>98,000円</strong>（税込）</p>
        </div>
        <div className="pricing-card">
          <p><strong>公開後の運用・保守（任意）</strong></p>
          <p className="pricing-amount"><strong>シシノテへの月額 0円〜</strong>（税込）</p>
          <p>更新・管理代行（月2回更新込み）の「おまかせ保守」は <strong>月額 4,980円</strong>（税込）／いつでもシシノテ月額0円（Wix実費のみ）へ切替OK</p>
        </div>
      </div>
      <div className="pricing-notes">
        <p>※公開後のサイト維持には、Wixの有料プラン料金（標準「ライト」プラン目安：月1,000〜1,500円程度）や独自ドメイン費用などの実費が別途かかります（お店からWix等へ直接お支払い）。</p>
      </div>
      <ul className="pricing-badges">
        <li>ドメインは最初からお店名義</li><li>Wix管理権限はお店へ引き渡しOK</li><li>最低契約期間なし・解約金なし</li>
      </ul>
      <Button href="#contact" large>30分の無料相談・簡易診断を予約する</Button>
      <p><a href="#subsidy-teaser">持続化補助金を使ってHP＋チラシをまとめて作りたい方はこちら ↓</a></p>
    </Container>
  </section>
);

const PainBar = () => (
  <section className="pain-bar" aria-label="よくあるお悩み">
    <div className="pain-inner">
      <h3>こんなお悩み、<span className="underline">すべてお任せください</span></h3>
      <ul className="pain-list">
        <li>写真がスマホで撮ったものしかない</li>
        <li>文章を書く時間がない</li>
        <li>何を載せればいいかわからない</li>
        <li>大手の制作会社は高くて手が出ない</li>
        <li>SNSはあるけれどWebサイトがない</li>
        <li>古いWebサイトを刷新したい</li>
      </ul>
    </div>
  </section>
);

window.Container = Container;
window.Eyebrow = Eyebrow;
window.SectionHead = SectionHead;
window.Button = Button;
window.Header = Header;
window.Hero = Hero;
window.PainBar = PainBar;
