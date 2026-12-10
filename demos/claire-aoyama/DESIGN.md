---
name: Dental Clinic Claire Aoyama Design System
version: 1.0.0
reference: https://www.dc-alaise.jp/
description: Quiet-luxury Tokyo dental clinic design system & rich scroll-motion architecture.
---

# DENTAL CLINIC CLAIRE AOYAMA — Design System & Motion Spec

## 1. Brand & Aesthetic Mood
**クレール青山歯科（DENTAL CLINIC CLAIRE AOYAMA）** — 表参道駅徒歩2分。マイクロスコープ精密治療・インプラント・審美補綴・噛み合わせ専門のクワイエット・ラグジュアリー歯科クリニック。
- **Tone**: 清潔感と温もりを両立した「銀座・青山エディトリアル医療」。深みのあるバーガンディブラウン、マゼンタ差し色、温かなブラッシュクリームの余白、洗練された4書体構成。

---

## 2. Design Tokens

```yaml
colors:
  brand:
    brown: "#643B38"
    brown_deep: "#8B3E38"
    brown_light: "#A3665F"
    magenta: "#A32F76"
    gold: "#A3772F"
    taupe: "#A29E92"
  surface:
    white: "#FFFFFF"
    bg1: "#F9F9F9"
    bg2: "#F7F5F5"
    bg3: "#F9F5F3"
    bg4: "#FDFBFA"
    marquee_tint: "#F1E9E5"
    table_head: "#EFE9E7"
    footer_bg: "#231F20"
  ink:
    dark: "#524B44"
    body: "#383939"
    muted: "#7D7670"
    footer_tx: "#918F8F"
  border:
    hairline: "#D9D3D0"
    soft: "#E3DEDB"

typography:
  font_family:
    display_en: "'Cormorant Garamond', Georgia, serif"
    script_en: "'Parisienne', cursive"
    serif_jp: "'Shippori Mincho', 'Yu Mincho', serif"
    sans_jp: "'Noto Sans JP', -apple-system, sans-serif"
  scale:
    hero_catch: { size: "clamp(28px, 3.8vw, 56px)", family: "{typography.font_family.serif_jp}", weight: 500, line_height: 1.38 }
    display_feature: { size: "clamp(54px, 6.4vw, 92px)", family: "{typography.font_family.display_en}", weight: 400, color: "{colors.brand.magenta}" }
    marquee: { size: "clamp(48px, 6.8vw, 96px)", family: "{typography.font_family.display_en}", weight: 300, color: "{colors.surface.marquee_tint}" }
    script_label: { size: "clamp(28px, 2.8vw, 38px)", family: "{typography.font_family.script_en}", color: "{colors.brand.magenta}", rotate: "-11deg" }
    equip_num: { size: "64px", family: "{typography.font_family.display_en}", weight: 400, color: "{colors.brand.brown_light}" }
    body: { size: "15px", family: "{typography.font_family.sans_jp}", line_height: 1.95 }
```

---

## 3. Rich Motion System
- **Easings**:
  - `--ease`: `cubic-bezier(.22, .72, .2, 1)`
  - `--ease-out`: `cubic-bezier(.16, 1, .3, 1)`
  - `--ease-pop`: `cubic-bezier(.2, 1.25, .4, 1)`
- **Scroll Progress Bar (`.a-progress`)**: Fixed `2px` top bar (`linear-gradient(90deg, #A3665F, #8B3E38)`), `transform: scaleX(var(--p))`.
- **Hero Choreography**:
  1. Split dual-photo entrance (`0.10s`, `0.28s`, `1.2s` fade + `scale(1.06 -> 1)`).
  2. Line-masked serif catchphrase (`data-split`, `.a-line__i`, `0.58s` & `0.72s`).
  3. Lead copy fade-up (`1.02s`).
  4. Three staggered `124px` circular burgundy badges (`1.18s–1.40s`); hover pops `-6px scale(1.04)` and rotates `✦` by `180deg`.
  5. Infinite vertical light-pulse scroll line (`2.2s`).
- **Scroll Reveals**:
  - `[data-anim="up|left|right|zoom|pop"]` via `IntersectionObserver` (`.is-in`).
  - `[data-anim="clip"]` (`clip-path: inset(0 0 100% 0) -> inset(0)` paired with inner `img` `scale(1.14 -> 1)` over `1.45s`).
  - `[data-stagger]` cascading delays (`60–110ms`).
  - `[data-parallax]` smooth `requestAnimationFrame` scroll offset (`--py`).
- **Signature Interactive Components**:
  - Infinite 38s Cormorant Garamond watermark marquee (pauses & deepens on hover).
  - Hover mega-menu dropdown + left-to-right nav underline.
  - Worry 4×2 cards with overhanging circular avatars + bobbing burgundy `clip-path` triangle pointer.
  - Team Care Hub-and-Spoke diagram with infinite `@keyframes pulseRing` sonar ripple and 8 interactive satellite nodes.
  - Horizontal Doctors carousel with smooth scroll + prev/next burgundy pill controls.
  - All animations gracefully respect `@media (prefers-reduced-motion: reduce)`.
