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
  if (type === "submit") {
    return (
      <button className={cls} type={type || "button"} onClick={onClick} disabled={disabled}>
        {children}
      </button>
    );
  }
  return <a className={cls} href={href} onClick={onClick}>{children}</a>;
};

// ========================================================================
// HEADER
// ========================================================================
const Header = ({ pricing }) => {
  const [open, setOpen] = React.useState(false);
  return (
    <header className="site-header">
      <a className="brand" href="index.html" aria-label="シシノテ トップへ">
        <img className="brand-logo-full" src="assets/shishinote-logo-full.png" alt="シシノテ" />
      </a>
      <button className="nav-toggle" type="button" aria-expanded={open} aria-controls="site-nav" aria-label="メニュー" onClick={() => setOpen(v => !v)}>
        <svg width="18" height="14" viewBox="0 0 18 14" fill="none" xmlns="http://www.w3.org/2000/svg">
          <rect width="18" height="2" rx="1" fill="#111827"/>
          <rect y="6" width="18" height="2" rx="1" fill="#111827"/>
          <rect y="12" width="18" height="2" rx="1" fill="#111827"/>
        </svg>
      </button>
      <nav id="site-nav" className={`site-nav${open ? " is-open" : ""}`} aria-label="主要メニュー">
        <a href="index.html#service" onClick={() => setOpen(false)}>できること</a>
        <a href="index.html#works" onClick={() => setOpen(false)}>制作実績</a>
        <a href="index.html#why" onClick={() => setOpen(false)}>選ばれる理由</a>
        <a href="pricing.html" aria-current={pricing ? "page" : undefined}>料金プラン</a>
        <a href="index.html#flow" onClick={() => setOpen(false)}>制作の流れ</a>
      </nav>
      <a href="#contact" className="header-cta">無料相談</a>
    </header>
  );
};

const CONSULTATION_TOPICS = [
  "まだ決まっていない",
  "HPスタートプラン 39,800円",
  "きほん揃えプラン 98,000円",
  "ぜんぶ揃えプラン 149,800円",
  "補助金を使う場合のお見積もり相談",
];

const ContactForm = () => {
  const [topic, setTopic] = React.useState(() => {
    const requestedTopic = new URLSearchParams(window.location.search).get("topic");
    return CONSULTATION_TOPICS.includes(requestedTopic) ? requestedTopic : CONSULTATION_TOPICS[0];
  });
  const [busy, setBusy] = React.useState(false);
  const [status, setStatus] = React.useState({ state: "", msg: "" });

  React.useEffect(() => {
    const selectSubsidy = () => setTopic("補助金を使う場合のお見積もり相談");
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
          <h2 className="section-title">まずは30分の無料相談で、お店の予約導線をチェックしませんか？</h2>
          <ul className="consultation-perks">
            <li><strong>現状かんたん診断</strong>（Googleマップ・SNS・予約導線の改善点3つ）</li>
            <li><strong>1ページ構成ラフ提示</strong>（お店に合わせたたたき台をその場で確認）</li>
            <li><strong>総額の明朗お見積り</strong>（初期費用・月額費用を事前にご案内）</li>
          </ul>
          <p>オンライン対応・強引な営業なし・スマホ参加OK</p>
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
              {CONSULTATION_TOPICS.map(option => <option key={option}>{option}</option>)}
            </select>
          </label>
          <label>
            <span className="field-label">ご相談内容（任意）</span>
            <textarea name="messageBody" rows="4" placeholder="業種・店舗エリア・現状のWeb有無など、わかる範囲でお書きください。" />
          </label>
          <p className="form-status" data-state={status.state} aria-live="polite">{status.msg}</p>
          <Button type="submit" variant="primary" full disabled={busy}>
            {busy ? "送信中..." : "30分の無料相談を予約する"}
          </Button>
          <p style={{ margin: 0, fontSize: 11, color: "var(--muted)", fontWeight: 700, textAlign: "center" }}>
            送信いただいた情報は、ご相談対応のみに利用します。
          </p>
        </form>
      </Container>
    </section>
  );
};

const Footer = () => (
  <footer className="site-footer">
    <div className="container footer-inner">
      <a className="brand" href="index.html">
        <img src="assets/shishinote-logo-mark.png" alt="" width="36" height="36" />
        <span>シシノテ</span>
      </a>
      <nav className="footer-links" aria-label="サイトメニュー">
        <a href="index.html">トップ</a>
        <a href="pricing.html">料金プラン</a>
        <a href="index.html#works">制作実績</a>
        <a href="index.html#faq">よくある質問</a>
        <a href="#contact">無料相談</a>
      </nav>
      <nav className="footer-links" aria-label="ご利用に関するご案内">
        <a href="terms.html#disclosure">特定商取引法に基づく表記</a>
        <a href="terms.html#privacy">プライバシーポリシー</a>
        <a href="terms.html#cancellation">ご利用規約・キャンセル規定</a>
      </nav>
      <small className="footer-copy">© 2026 シシノテ</small>
    </div>
  </footer>
);

const StickyCTA = ({ pricing }) => {
  const [showPricingLink, setShowPricingLink] = React.useState(pricing);

  React.useEffect(() => {
    if (pricing || !("IntersectionObserver" in window)) return;
    const hero = document.getElementById("top");
    const observer = new IntersectionObserver(([entry]) => setShowPricingLink(!entry.isIntersecting));
    observer.observe(hero);
    return () => observer.disconnect();
  }, [pricing]);

  return (
    <div className="sticky-cta">
      {showPricingLink && (
        <Button variant="secondary" href={pricing ? "#plans" : "pricing.html"}>
          {pricing ? "制作プランへ" : "料金を見る"}
        </Button>
      )}
      <Button href="#contact">無料相談する</Button>
    </div>
  );
};

const FAQItems = ({ items }) => (
  <div className="faq-grid">
    {items.map(([question, answer]) => (
      <details key={question}>
        <summary>{question}</summary>
        <p>{answer}</p>
      </details>
    ))}
  </div>
);

const PriceCards = ({ cards }) => (
  <div className={`price-grid${cards.length === 2 ? " price-grid-two" : ""}`}>
    {cards.map(({ title, amount, unit, badge, lead, features, note }) => (
      <article key={title} className={`price-card${badge ? " featured" : ""}`}>
        {badge && <span className="price-badge">{badge}</span>}
        <h3>{title}</h3>
        {amount && <p className="price-amount"><strong>{amount}</strong>{unit}</p>}
        {lead && <p>{lead}</p>}
        {features && <ul>{features.map(feature => <li key={feature}>{feature}</li>)}</ul>}
        {note && <p className="price-card-note">{note}</p>}
      </article>
    ))}
  </div>
);

const Notes = ({ lines }) => (
  <div className="price-notes">{lines.map(line => <p key={line}>{line}</p>)}</div>
);

// React renders after the browser first resolves the URL fragment.
const useInitialAnchor = () => {
  React.useLayoutEffect(() => {
    const anchor = window.location.hash.slice(1);
    document.getElementById(anchor === "proof" ? "works" : anchor)?.scrollIntoView({ behavior: "instant" });
  }, []);
};
