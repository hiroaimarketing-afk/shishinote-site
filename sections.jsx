// シシノテ — 料金の理由・写真補正例

const Reasons = () => (
  <section className="section pricing-section" id="why">
    <Container>
      <h2 className="section-title" id="why-title">「最初の見積もりと違う」「ずっと月額が抜けない」をなくしました。</h2>
      <div className="pricing-grid">
        <article className="pricing-card">
          <h3>必要なものをすべて含んだ買い切り価格</h3>
          <p>文章のたたき台作成、スマホ写真の明るさ・色味補正、予約ボタンへの導線設計、スマホ画面対応まで制作費に含まれています。表示価格以外に、ご説明のない追加費用はいただきません。</p>
        </article>
        <article className="pricing-card">
          <h3>公開後の保守は「任意」。当社への月額費用は0円にできる</h3>
          <p>「最初は更新も全部まかせたい」「落ち着いたら毎月の固定費を最小限にしたい」に合わせて、公開後のプランは毎月自由に見直せます。保守を外せば<strong>シシノテへの月額費用は0円になり、毎月かかるのはWixのプラン料金（実費）だけ</strong>。最低契約期間も解約金もありません。</p>
          <div className="pricing-notes">
            <p>※標準のWix「ライト」プランで月1,000〜1,500円程度が目安です（独自ドメイン費用等は実費）。</p>
          </div>
        </article>
        <article className="pricing-card">
          <h3>ドメインもWixサイトも、最初からお店のもの</h3>
          <p>ホームページの住所（ドメイン）は最初からお店の名義でご用意し、サイト本体もお店のWixアカウント上で制作します。公開後（または保守終了時）は管理権限を完全にお店へお渡しし、シシノテ側の権限を外せるため、自社更新や将来の引き継ぎも安心です。</p>
        </article>
      </div>
    </Container>
  </section>
);

// ========================================================================
// BEFORE / AFTER — slider showing photo correction
// ========================================================================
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
        <img className="after" src={after} alt="" />
        <img className="before" src={before} alt="" />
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

window.Reasons = Reasons;
window.BeforeAfter = BeforeAfter;
