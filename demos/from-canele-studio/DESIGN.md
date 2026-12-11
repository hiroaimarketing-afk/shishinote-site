---
name: FROM CANELÉ STUDIO Design System & Motion Spec
version: 1.0.0
reference: https://nougatshop.jp/
description: Warm editorial patisserie design system & motion specification modeled on FROM NOUGAT SHOP (nougatshop.jp).
---

# FROM CANELÉ STUDIO — Design System & Motion Specification

## 1. Brand Concept & Aesthetic Mood
- **Brand**: **FROM CANELÉ STUDIO**（代々木上原のカヌレ＆焼き菓子専門店）
- **Concept**: 「大切なあの人に届けたい、ちょっと特別な焼きたてカヌレのお店です。」
- **Aesthetic**: `nougatshop.jp` の温かく愛らしいエディトリアル洋菓子世界観を忠実踏襲。ピーチベージュ（`#f0d2b4`）の紙グレイン空間に、巨大なカプセル楕円マスク写真、2軸浮遊する手描き小鳥、縦書き見出し、丸角50pxの商品カード、22vwのぼかし透かし文字を配置する。

---

## 2. Design Tokens

```yaml
colors:
  surface:
    main: "#f0d2b4"
    sub: "#ffe7ce"
    white: "#ffffff"
    mobile_cta: "rgba(153, 153, 153, 0.98)"
  ink:
    primary: "#000000"
    on_peach: "#ffffff"
  seasonal:
    spring: "#F5B2B2"
    summer: "#FFF67F"
    winter: "#D2AFA0"
  border:
    hairline: "#000000"

typography:
  font_family:
    display_en: "'Outfit', 'Space Grotesk', sans-serif"
    jp_body: "'Zen Kaku Gothic New', 'Hiragino Kaku Gothic ProN', sans-serif"
  scale:
    section_en: { size: "36px", weight: 500, tracking: "0.06em" }
    section_jp: { size: "16px", weight: 500, tracking: "0.2em" }
    concept_vert_jp: { size: "36px", writing_mode: "vertical-rl", line_height: 1.6 }
    body: { size: "16px", line_height: 2.1, tracking: "0.06em" }
    watermark_sticky: { size: "22vw", line_height: 0.82, filter: "blur(9px)" }
```

---

## 3. Motion & Interaction Specification (from nougatshop.jp)

1. **Pulse Loading Overlay (`.loading_area`)**:
   - `#f0d2b4` 全画面背景の中央で `50px` 白円が `@keyframes pulse`（`scale(0.2) ↔ scale(1)`, `0.8s infinite alternate ease-in-out`）。`900ms` 後にフェードアウト。
2. **Hero Entrance & Scroll-Out Fade**:
   - 固定配置のカプセル楕円スライダー（`border-radius: 99999px`、`margin: 10svh 6svw`）が `4.2s` 間隔のゆったりクロスフェード。
   - スクロール量（`scrollY / innerHeight`）に応じて Hero 写真と小鳥イラストが滑らかにフェードアウトし、下層コンテンツが上に覆い被さる。
   - 左上ロゴは `scrollY > 680` で縮小＋左上寄りにトランジション（`.scrolllogo`）。
3. **2-Axis Decoupled Floating Bird (`.tori`)**:
   - 手描き白線画の小鳥が X軸（`7.2s ease-in-out infinite alternate-reverse`, `-10% ↔ +10%`）と Y軸（`1.8s`, `-15% ↔ +15%`）の独立ループでリサージュ軌道のように漂う。
4. **3-Speed Scroll Reveals**:
   - `.effect_fadeinup`（`1.4s`, `40px`）、`.effect_fadeinup_late`（`1.5s`, `80px`）、`.effect_fadeinup_late_2`（`2.4s`, `80px`）の3段階ディレイで優雅に浮上。
5. **Dual Counter-Scrolling Image Marquee**:
   - 上段は左方向（`22s linear infinite`）、下段は右方向（`22s linear infinite`）へ切れ目なく流れる2段写真帯。
6. **Sticky Blurred Watermark + Overlapping Member Card**:
   - `#ffe7ce` 背景上で `22vw` の巨大ブランド文字が `position: sticky; top: 0; filter: blur(9px)` で追従し、楕円ポートレートと縦書き役職がはみ出す白カードが重なる。
7. **Fixed Background Parallax Break (`.fixed_bg_area`)**:
   - `100vh` 全幅の `background-attachment: fixed` 写真ブレイク。
8. **Full-Screen Menu Drawer**:
   - 右上2本線がホバーで寄り、クリックで `X` に変形しつつ全画面 `#f0d2b4` メニューがフェード展開（各項目が下から順番にスライドアップ）。
