# DESIGN.md — シシノテ 制作ポートフォリオ（SHISHINOTE WORKS ARCHIVE）
> Reference Art Direction & Motion: Subframe Inspiration (`Office Commun` × `Signal-A Studio` × `Obys Agency`) & Subframe Motion Library (`project-index`, `contact-sheet`, `shutter-scene`)

## 1. コンセプト
地域の店舗・クリニック・サロン向けに、**「ホームページ」「A4チラシ」「SNS投稿」「LINEリッチメニュー」** の4メディアを世界観ごと一貫制作する「シシノテ」の公式ポートフォリオアーカイブ。

## 2. カラーシステム
| Token | Hex | 用途 |
| :--- | :--- | :--- |
| `--bg` | `#FAF8F5` | ウォームオフホワイト主背景 |
| `--surface` | `#FFFFFF` | ギャラリーマット・ライトボックス・カード面 |
| `--surface-warm` | `#F2EDE6` | インデックスプレビュー背景・補助帯 |
| `--ink` | `#181512` | 主テキスト・太字ディスプレイ・アクティブ枠 |
| `--ink-muted` | `#6D655E` | キャプション・メタデータ・業種ラベル |
| `--accent` | `#E8533F` | シシノテ朱赤（アクティブ強調・CTA・ドット・バッジ） |
| `--line` | `rgba(24, 21, 18, 0.14)` | エディトリアル1pxヘアライン罫線 |

## 3. タイポグラフィ
- **ディスプレイ和文（明朝 × ゴシック混植）**: `'Shippori Mincho', serif` + `'Zen Kaku Gothic New', sans-serif`
- **欧文インデックス・番号・時計**: `'Cormorant Garamond', serif` + `'DM Mono', monospace`

## 4. レイアウト & モーション仕様
1. **Editorial Typographic Hero + Floating Cutouts**:
   - 明朝とゴシックを織り交ぜたステートメント（`Signal-A Studio` 流）＋東京リアルタイム時計＋4メディア実績カウンター。
   - NanoBanana3生成・透過処理済みの3D/クラフト装飾オブジェクト（デザインツール、カラーチップ、スタンプCTA）がスクロール＆マウスに呼応して緩やかに浮遊。
2. **4メディア切替タブ（Sliding Pill Indicator）＋ 業種フィルター**:
   - `ブランド一括（4点セット）`（`Office Commun` 流の横1列ストリップ：HP＋チラシ＋SNS＋LINEを1行で比較）
   - `ホームページ` / `A4チラシ` / `SNS投稿` / `LINEリッチメニュー`（各メディアに最適なアスペクト比＆フレームで表示）
3. **Interactive Works Index（Subframe `project-index` モーション）**:
   - 左側にヘアライン区切りの案件リスト、右側にシャドウ付きプレビューウィンドウ。行ホバーで右プレビュー画像がクロスフェード切替し、アクティブ行が朱赤 `#E8533F` に強調される。
4. **Contact-Sheet 4-Media Lightbox（Subframe `contact-sheet` モーション）**:
   - 任意の制作物をクリックすると、そのブランドの **HP / チラシ / SNS / LINE の4種をタブで瞬時に見比べられる拡大モーダル** が展開し、実稼働デモURLへも遷移可能。
5. **Staggered Shutter Reveal（Subframe `shutter-scene`）& Magnetic CTA**:
   - スクロール時の時間差リビールと、NanoBanana3生成の透過スタンプ型CTAボタンの回転・ホバー演出。
