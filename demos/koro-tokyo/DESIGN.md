---
name: KŌRO TOKYO Design System
version: 1.0.0
inspiration: https://www.stereoscopecoffee.com/
description: Architectural specialty coffee & cafe design system inspired by Stereoscope Coffee via Subframe Inspiration & Motion Guidance.
---

# KŌRO TOKYO — Design System & Motion Specification

## 1. Brand & Art Direction
**KŌRO TOKYO** is a fictional Tokyo specialty coffee roastery and cafe with three spaces in **Kiyosumi-Shirakawa (Roastery)**, **Yoyogi-Uehara (Stand)**, and **Minami-Aoyama (Salon)**.

Committed to the visual direction of **Stereoscope Coffee** (`https://www.stereoscopecoffee.com/`):
- **Gallery-Neutral Canvas**: Crisp cool-neutral gray (`#DCDCDC`) hero stage transitioning into pure architectural white (`#FFFFFF`) and warm paper (`#F5F4F1`) spec-sheet sections.
- **1px Spec-Sheet Hairline Grid**: Structural thin charcoal rules (`1px solid #1D1D1B`) divide editorial copy, roast cards, menu specs, and store hours like a minimalist architectural monograph.
- **Hero Centerpiece**: A tactile **3D floating kraft-paper coffee bag** rendered in Three.js with realistic paper bump texture, subtle pointer tilt, scroll rotation, and an interactive bottom ambient café sound player bar.
- **Photographic Restraint**: Desaturated architectural concrete, cedar wood counters, ceramic pour-over vessels, and rich crema accents.

---

## 2. Design Tokens

```yaml
colors:
  surface:
    hero_stage: "#DADADA"
    canvas: "#FFFFFF"
    card_subtle: "#F5F4F1"
    kraft_warm: "#C8A67E"
    ink_surface: "#181816"
  ink:
    primary: "#1D1D1B"
    secondary: "#575652"
    muted: "#8C8A84"
    on_dark: "#F5F4F1"
  border:
    rule: "#1D1D1B"
    rule_soft: "rgba(29, 29, 27, 0.16)"
  accent:
    roast_amber: "#B87333"
    matcha_slate: "#4D6354"

typography:
  font_family:
    sans: "'Space Grotesk', 'Noto Sans JP', -apple-system, sans-serif"
    body: "'Inter', 'Noto Sans JP', -apple-system, sans-serif"
    mono: "'JetBrains Mono', ui-monospace, monospace"
  scale:
    wordmark_hero: { size: "clamp(15px, 1.4vw, 19px)", weight: 500, tracking: "0.24em" }
    display_lg: { size: "clamp(36px, 5vw, 72px)", weight: 400, tracking: "-0.03em", line_height: 1.05 }
    section_label: { size: "11px", weight: 500, tracking: "0.14em", transform: "uppercase" }
    body_editorial: { size: "15px", weight: 400, line_height: 1.7 }
    mono_spec: { size: "11.5px", weight: 400, tracking: "0.04em" }
    footer_wordmark: { size: "clamp(54px, 11.5vw, 180px)", weight: 300, tracking: "0.06em" }

spacing:
  section_pad_y: "clamp(56px, 8vw, 112px)"
  gutter: "clamp(18px, 3vw, 40px)"
  rule_width: "1px"
```

---

## 3. Motion Language (Aligned with Subframe Motion Guidance)
- **Primary Curve**: `cubic-bezier(0.22, 1, 0.36, 1)` for all entrances, hovers, and card transitions.
- **Scroll-Triggered Reveals**: One-time `IntersectionObserver` reveals (`24px` upward travel, `450ms`, `40ms` stagger across grid children). Never hijacks native scroll.
- **Hero 3D Kraft Bag**: Real-time Three.js 3D gusseted coffee bag with kraft paper micro-grain, printed typographic label texture, smooth pointer parallax tilt, drag-to-spin, and subtle scroll-linked rotation.
- **Roast Card Flip (`card-flip` inspired)**: Clicking any coffee bean card flips smoothly in 3D (`rotateY(180deg)`) to reveal origin altitude, process, brew recipe, and animated tasting profile bars.
- **Parallax Photo Strip (`parallax-plates` inspired)**: Horizontal architectural gallery strip of Tokyo cafe spaces where each photograph translates inside its cropped frame relative to scroll progress.
- **Interactive Menu Picker**: Switching cafe drinks/sweets cross-fades high-res photography with a subtle scale-settle (`1.04 -> 1.0`) and updates monospace extraction specs.
- **Live Tokyo Clocks**: Three real-time analog + digital JST clocks for Kiyosumi-Shirakawa, Yoyogi-Uehara, and Minami-Aoyama with live open/closed status badges.
- **Ambient Cafe Sound Bar**: Web Audio API warm acoustic Rhodes chord + gentle vinyl/rain ambiance, strictly opt-in (paused by default, WCAG 2.2.2 compliant).
- **Reduced Motion**: Respects `@media (prefers-reduced-motion: reduce)` across CSS and WebGL.
