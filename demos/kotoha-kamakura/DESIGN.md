---
name: KotoHa Kamakura Design System & Motion Spec
version: 1.0.0
reference: https://matoka.jp/
description: Wa-Modern artisanal confectionery & tea atelier design system and motion specification inspired by MatoKa (matoka.jp).
---

# KotoHa（コトハ）鎌倉 — Design System & Motion Specification

## 1. Brand Concept & Aesthetic Mood
- **Brand**: **KotoHa（コトハ）** — 鎌倉・長谷の和菓子と焙じ茶の工房 (*Wagashi & Roasted Tea Atelier in Kamakura*)
- **Tagline**: 「鎌倉の、ひと息に寄り添う。」
- **Aesthetic**: `matoka.jp` の「静謐な和モダン・工芸ミニマリズム」を踏襲。和紙のような温かなオフホワイトテクスチャと純白を交互に切り替え、鎌倉の苔と竹林を思わせる深いフォレストグリーン（`#354835` / `#495b4c`）、左200pxの縦書きインデックスレール、手描き墨の輪（円環・飛沫）モチーフで上質な余白を演出する。

---

## 2. Design Tokens

```yaml
colors:
  brand:
    forest_deep: "#354835"
    forest_multiply: "#283f2c"
    moss_primary: "#495b4c"
    charcoal_green: "#333b35"
    sage_muted: "#8f978f"
  surface:
    white: "#FFFFFF"
    washi_base: "#F6F5F1"
    washi_subtle: "#EFECE6"
  ink:
    heading: "#333333"
    body: "#6d706d"
    on_dark: "#FFFFFF"
    on_dark_muted: "rgba(255, 255, 255, 0.72)"
  border:
    hairline_dark: "rgba(51, 59, 53, 0.18)"
    hairline_light: "rgba(255, 255, 255, 0.22)"

typography:
  font_family:
    en_serif: "'Domine', Georgia, serif"
    jp_body: "'Zen Kaku Gothic New', 'Noto Sans JP', sans-serif"
    jp_mincho: "'Shippori Mincho', serif"
  scale:
    rail_label: { size: "12px", writing_mode: "vertical-rl", tracking: "0.08em" }
    story_body: { size: "15.5px", line_height: 2.35, tracking: "0.05em", color: "{colors.ink.body}" }
    section_desc: { size: "14px", line_height: 2.0, tracking: "0.04em", color: "{colors.ink.body}" }
    cta_pill: { size: "14px", family: "{typography.font_family.en_serif}", tracking: "0.04em" }
    footer_cta: { size: "22px", family: "{typography.font_family.en_serif}" }
```

---

## 3. Motion & Interaction Specification (from matoka.jp)

1. **Hero Entrance Choreography**:
   - Full-viewport white veil fades out (`700ms cubic-bezier(0, 0, 0.5, 1)`), Hero background clears from `filter: blur(5px); opacity: 0;` (`delay: 100ms`).
   - Top-right vertical calligraphy tagline (`鎌倉の、ひと息に寄り添う。`) clears from `blur(5px); opacity: 0;` (`delay: 650ms, 800ms`).
   - Top-left stacked logo (`Ko / to / Ha`) fades in (`delay: 850ms, 800ms`).
2. **Hero Full-Bleed Ken Burns Slider**:
   - Active slide fades to `opacity: 1` (`700ms linear`) while slowly zooming out `scale(1.06 -> 1.0)` over `4.5s linear`. Pagination dots bottom-center.
3. **Bottom Forest-Green Utility Bar (`#354835`)**:
   - Continuous scrolling `NEWS` ticker + Opening hours + Kamakura address + Instagram icon.
4. **Sticky Fixed Header (`#header`)**:
   - Appears smoothly once scrolled past Hero (`opacity: 0 -> 1`, `500ms`), compact dark logo left + horizontal `Domine` nav links right.
5. **Scroll-Triggered `.appear` Reveals**:
   - All section photos, copy blocks, and mosaics enter from `opacity: 0; transform: translateY(56px);` to `opacity: 1; transform: translateY(0);` (`800ms cubic-bezier(0.5, 1, 0.89, 1)`).
6. **Story Giant Watermark Marquee**:
   - Faint background text (`Wagashi & Roasted Tea Atelier in Kamakura`) scrolling continuously (`120s linear infinite`).
7. **1+3 Zero-Gap Bento Photo Mosaics (EAT IN & GIFT)**:
   - Left 1 large square + Right 1 wide + 2 small squares (`gap: 0`), subtle `scale(1.04)` zoom on hover inside cropped frames.
8. **TAKE OUT Continuous Horizontal Photo Strip**:
   - Edge-to-edge smooth horizontal gallery strip + overlapping hand-drawn sumi-ink ring motif bridging into the deep-green footer.
9. **Button & `PAGE TOP` Micro-Interactions (`400ms ease-out`)**:
   - `#495b4c` pill CTAs invert to white fill with `#495b4c` border/text and nudge arrow `translate(2px, -2px)`.
   - `PAGE TOP` white circle slides the upward arrow out (`-20px`) while a second arrow slides in from below (`+20px`).
