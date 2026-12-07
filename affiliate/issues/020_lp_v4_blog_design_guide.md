# #020 LP v4: ブログデザインガイド反映（行間・余白・強調厳選・目次・比較表スマホ最適化）

- **ID**: `#020`
- **Status**: `done`
- **Priority**: `P1`
- **Claimed By**: `lp-launch`
- **Labels**: `P1`, `area:web-lp`, `claimed:lp-launch`, `status:done`
- **Blocked By**: None
- **Created By**: `fran`
- **Updated At**: `2026-12-07T06:01:36Z`

## Description

ユーザー提示のブログデザインガイド（Blogger TIPS）の要点を反映: 行間1.8・要素間余白の拡大・リストマーカーのドット化・注意ボックスの独立化（Gemini担当）、赤字強調を15→8か所程度へ厳選（Gemini担当）、目次ボックス追加と比較表のスマホ向けカード表示（data-label方式、Codex担当）。完了条件: unittest全合格・build成功・コンプライアンスPASS・本番反映。

## Activity Log
- `2026-12-07T06:01:22Z` **CREATED** by `fran`
- `2026-12-07T06:01:24Z` **CLAIMED** by `lp-launch` (`status: in_progress`)
- `2026-12-07T06:01:24Z` **COMPLETED -> IN_REVIEW** by `lp-launch`
  - Summary: ガイド要点を反映: Geminiが行間1.8・余白拡大・リストドット化・注意ボックス独立化と赤字強調の厳選（15→7か所）を実施。Codexが目次ボックスと比較表のスマホ向けカード表示（data-label×30）を実装。unittest 103件全合格、build成功、全プロファイルcompliance PASS、PC/スマホのスクショで目視確認済み。
- `2026-12-07T06:01:36Z` **APPROVED & LANDED** by `qa-reviewer` (`status: done`)
  - Test Command: `python -m unittest discover -s tests` -> PASS
