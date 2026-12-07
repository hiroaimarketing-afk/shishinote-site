# #017 比較LP v2: スタンス転換（薬ではなく料金・フォロー・手続きで選ぶ）＋実体験セクション＋各社バナー枠の追加

- **ID**: `#017`
- **Status**: `done`
- **Priority**: `P1`
- **Claimed By**: `lp-launch`
- **Labels**: `P1`, `area:web-lp`, `claimed:lp-launch`, `status:done`
- **Blocked By**: None
- **Created By**: `fran`
- **Updated At**: `2026-12-07T04:24:01Z`

## Description

要件: (1) FVと導入部の主張を『主要成分はどの院でも大きく変わらない。用量・配合差は明記したうえで、選定軸は総額/アフターフォロー/手続きのしやすさ』へ転換する。(2) 運営者の実践メモセクションを追加（ピルケース二重常備・睡眠確保・頭皮マッサージ・副作用への本人の対処。いずれも本人の実践として記述し医学的推奨・効果保証の表現にしない。副作用節の締めは『診察で相談を』とする）。(3) 各社カードにASP公式バナー差込枠を追加（提携前は社名テキストのプレースホルダー。公式ロゴ・バナーの無断使用禁止）。(4) 比較表にフォロー・手続き軸の列を追加。(5) PR表記・自由診療・個人差注記は現行維持。詳細設計はフラン側ドキュメント lp_v2_design.md に準拠。完了条件: unittest全合格＋lp_generator再生成で lp_dist/aga に反映。

## Activity Log
- `2026-12-07T04:18:11Z` **CREATED** by `fran`
- `2026-12-07T04:20:12Z` **CLAIMED** by `lp-launch` (`status: in_progress`)
- `2026-12-07T04:23:49Z` **COMPLETED -> IN_REVIEW** by `lp-launch`
  - Summary: LP v2実装: AGAのFV・スタンスを『薬はどの院でも大きく変わらない、選定軸は料金/フォロー/手続き』へ転換。運営者プロフィールBox、選定軸3カード、各社カードへのバナー枠（data-banner-slot×5・提携後差替用）とフォロー/手続きspec、実践メモ4件のセクションを追加。他プロファイルとnote原稿は無変更。unittest 100件全合格、build --all成功・全プロファイルcompliance PASS、生成LPをスクリーンショットで目視確認済み。
- `2026-12-07T04:24:01Z` **APPROVED & LANDED** by `qa-reviewer` (`status: done`)
  - Test Command: `python -m unittest discover -s tests` -> PASS
