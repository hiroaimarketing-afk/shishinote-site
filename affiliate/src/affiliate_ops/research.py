"""Module 1: リサーチモジュール (data/trends_and_pains.json 生成).

30〜45歳男性ペルソナの外見・老化の悩みキーワード群から、
具体的なペインクラスタ・検索インテント・よくある誤解・検証ネタ・冒頭フック4型案を
構造化して出力する。

- オフラインでも決定論的に高品質かつ薬機法/景表法準拠の構造化データを生成する。
- Gemini API 連携フック（llm_callable）が渡された場合は、追加インサイトを安全に統合し、
  失敗時は例外で落とさずオフライン結果へフォールバックする。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Callable

from . import configure_stdio
from .config_loader import AppConfig, load_config, write_json_utf8
from .models import PainCluster, ResearchReport, utc_now_iso

# プロファイル別の検証済みベースナレッジ（全表現とも薬機法・景表法・医療広告GL準拠）
_PROFILE_KNOWLEDGE_BASE: dict[str, dict[str, Any]] = {
    "aga": {
        "keyword_seeds": [
            "AGA オンライン診療 比較 30代",
            "AGA クリニック 総額 解約条件",
            "フィナステリド 初期脱毛 期間 副作用",
            "育毛剤 AGA治療薬 違い 費用対効果",
            "AGA 無料相談 勧誘 断り方",
        ],
        "clusters": [
            {
                "cluster_id": "aga_pain_01",
                "pain_theme": "30代後半から生え際・頭頂部が気になり始めたが通院する時間がない",
                "target_segment": "30〜45歳会社員・管理職（平日帰宅が遅く通院困難）",
                "search_intents": [
                    "AGA オンライン診療 夜間 土日 予約",
                    "AGA 薬 自宅配送 バレない 梱包",
                ],
                "reader_emotions": ["Web会議やエレベーターの鏡で急に気になり始めた", "同僚や家族に知られず効率よく調べたい"],
                "common_misconceptions": [
                    "AGA治療は専門院へ毎月通わないと始められないと思い込んでいる",
                    "オンライン診療は医師の診察なしで薬だけ届くという誤解",
                ],
                "comparison_axes": [
                    "オンライン診療の対応時間帯（早朝・深夜・土日可否）",
                    "診察料・配送料とプライバシー配送対応",
                ],
                "verification_angles": [
                    "平日22時以降にスマホ予約から医師診察まで完結する主要クリニックの対応時間を整理",
                    "オンライン診療と対面診療それぞれの向き・不向き（血液検査や頭皮撮影の有無）を比較",
                ],
                "suggested_hooks": {
                    "loss_aversion": "通院の手間を理由に先延ばしすると対策コストが増えやすいAGA相談の始め方を整理した。",
                    "concrete_numbers": "主要5社のオンラインAGA診療を「対応時間・診察料・配送料」の3軸で横並び比較した。",
                    "myth_busting": "「AGAは毎月通院しないと無理」という思い込みで1年動けなかった30代会社員向けの整理。",
                    "target_callout": "平日は残業で病院に行けない35〜45歳男性向けに、オンライン診療の現実的な比較軸をまとめた。",
                },
                "recommended_offer_ids": ["aga_dmm_online", "aga_clinic_for", "aga_levcli"],
                "compliance_notes": [
                    "自由診療であり、処方の可否や効果・副作用には個人差がある旨を明記",
                    "最新料金・対応時間は公式サイト要確認と併記",
                ],
            },
            {
                "cluster_id": "aga_pain_02",
                "pain_theme": "オンラインAGAクリニックが多すぎて料金・総額・解約条件の違いが分からない",
                "target_segment": "比較検討層（初回割引と2ヶ月目以降総額の差を警戒する層）",
                "search_intents": [
                    "DMMオンラインクリニック クリニックフォア 比較 総額",
                    "AGA 定期便 解約 縛り 違約金",
                ],
                "reader_emotions": ["広告の安い月額だけ見て契約し後悔したくない", "2回目以降の通常価格と送料を含めた実額を知りたい"],
                "common_misconceptions": [
                    "広告表示の月額単価＝毎月単月で払える金額だと思い込んでしまう",
                    "全額返金保証は誰でも無条件で使えるという誤解",
                ],
                "comparison_axes": [
                    "予防プラン/発毛プランの月額目安とまとめ配送条件（要公式確認）",
                    "診察料・配送料・休止/解約のしやすさ",
                ],
                "verification_angles": [
                    "「月額〇〇円〜」の裏にある12ヶ月まとめ配送・配送料・処方なし診察料の条件差を一覧化",
                    "マイページから休止・解約しやすいサービスと事前確認が必要な項目をチェックリスト化",
                ],
                "suggested_hooks": {
                    "loss_aversion": "知らないと年間数万円ムダにしやすいオンラインAGAの「表示月額と総額の差」を整理した。",
                    "concrete_numbers": "主要5社のAGAクリニックを「診察料・送料・解約条件・返金条件」で比較したメモ。",
                    "myth_busting": "「一番安い広告表示＝総額が安い」とは限らない。オンラインAGA見積もりで見るべき3箇所。",
                    "target_callout": "オンラインAGAの比較表を見ても結局どこが違うか迷っている30〜40代男性向けに要点を絞った。",
                },
                "recommended_offer_ids": ["aga_dmm_online", "aga_clinic_for", "aga_levcli", "aga_hair_clinic"],
                "compliance_notes": [
                    "根拠なき最上級表現や無条件の返金断定表現を禁止",
                    "料金・返金条件は変更されるため必ず公式確認の注記を付す",
                ],
            },
            {
                "cluster_id": "aga_pain_03",
                "pain_theme": "フィナステリドやミノキシジルの副作用（初期脱毛・性欲減退等）やリスクが不安",
                "target_segment": "慎重派の検討層（体調・健康診断値・家族計画への影響を重視）",
                "search_intents": [
                    "フィナステリド 副作用 確率 初期脱毛 いつまで",
                    "AGA 血液検査 必要性 オンライン",
                ],
                "reader_emotions": ["髪のために体調や肝機能・仕事パフォーマンスを崩したくない", "メリットだけでなくデメリットも正直に知りたい"],
                "common_misconceptions": [
                    "初期脱毛が起きたら薬が合っていない失敗だと思い込んで自己中断してしまう",
                    "処方薬なら全員に同じ効果が出て副作用は稀だという誤解",
                ],
                "comparison_axes": [
                    "副作用相談体制・医師フォローの充実度",
                    "対面診療・血液検査への切替可否",
                ],
                "verification_angles": [
                    "無料オンライン診療で医師に必ず聞くべき副作用・既往歴・健康診断結果の質問リスト5項目",
                    "予防（守り）と発毛（攻め）でリスクと費用がどう変わるかをフラットに比較",
                ],
                "suggested_hooks": {
                    "loss_aversion": "副作用リスクを確認せずにAGA薬を選び始めて後悔しないための、医師への質問チェック5項目。",
                    "concrete_numbers": "AGA治療の検討前に確認したい「副作用・初期脱毛・血液検査」3つの判断軸を整理した。",
                    "myth_busting": "「AGA薬は飲めばすぐ変化が出る」という誤解。開始前のリスク確認と期間目安を冷静にまとめた。",
                    "target_callout": "フィナステリドやミノキシジルの副作用が怖くて一歩踏み出せない30代男性へ、確認手順を整理した。",
                },
                "recommended_offer_ids": ["aga_hair_clinic", "aga_clinic_for", "aga_gorilla_clinic"],
                "compliance_notes": [
                    "特定医薬品の服用を断定指示しない（医療行為の診断禁止）",
                    "適応・処方・副作用対応は必ず医師へ相談する導線にする",
                ],
            },
            {
                "cluster_id": "aga_pain_04",
                "pain_theme": "市販の育毛剤と医療機関の処方薬の違いが曖昧で無駄遣いを避けたい",
                "target_segment": "初期対策層（市販スカルプシャンプーや育毛トニックを試したが実感がない層）",
                "search_intents": [
                    "育毛剤 発毛剤 AGA処方薬 違い",
                    "市販 育毛剤 効果ない 切り替え タイミング",
                ],
                "reader_emotions": ["毎月数千円を市販品に使い続けるより根拠ある選択肢を比較したい", "まずは医学的ガイドライン上の位置づけを知りたい"],
                "common_misconceptions": [
                    "高価な市販育毛剤やサロンケアなら医療機関と同等の発毛作用があると思い込んでいる",
                    "クリニックに行くと必ず高額な発毛フルコースを契約させられるという誤解",
                ],
                "comparison_axes": [
                    "医薬部外品（頭皮環境ケア）と医薬品（医師処方）の役割の違い",
                    "予防プラン単剤から始める場合の月額目安（要公式確認）",
                ],
                "verification_angles": [
                    "市販育毛剤・第1類医薬品・オンラインAGA予防プランの役割とコスト構造を客観整理",
                    "まずは現状把握のために無料オンライン相談だけ活用する進め方を解説",
                ],
                "suggested_hooks": {
                    "loss_aversion": "役割の違いを知らずに市販品へ年間数万円かけ続けた過去の失敗から、AGA対策の整理軸をまとめた。",
                    "concrete_numbers": "市販ケアと医療機関処方、3つの選択肢の「目的・費用構成・確認ポイント」を比較整理した。",
                    "myth_busting": "「まず高い育毛シャンプーから」が遠回りになりやすい理由を、成分区分ベースでフラットに整理した。",
                    "target_callout": "ドラッグストアの育毛剤を半年試して迷っている30〜40代男性向けに、次の一手の確認軸をまとめた。",
                },
                "recommended_offer_ids": ["aga_dmm_online", "aga_levcli", "aga_clinic_for"],
                "compliance_notes": [
                    "市販品や他社製品への誹謗中傷を避け、医薬部外品と医薬品の制度的区分の違いとして客観記述する",
                ],
            },
            {
                "cluster_id": "aga_pain_05",
                "pain_theme": "対面クリニックでの高額ローン勧誘や営業トークに警戒心がある",
                "target_segment": "警戒心が強い会社員・自営業（納得してから都度払い・明確料金で選びたい層）",
                "search_intents": [
                    "AGA クリニック 勧誘 断り方 医療ローン",
                    "AGA 都度払い オンライン 安心",
                ],
                "reader_emotions": ["密室で数十万円のコースを勧められるのが怖い", "料金表が公開されていて自分で冷静に検討したい"],
                "common_misconceptions": [
                    "AGA治療は最初から医療ローンで数十万円組むのが普通という思い込み",
                    "無料相談を受けたらその場で契約しなければならないというプレッシャー",
                ],
                "comparison_axes": [
                    "公開料金の明確さと都度払い/定期便の選択肢",
                    "オンライン完結と対面専門院のメリット・デメリット",
                ],
                "verification_angles": [
                    "当日契約を避け、見積もりを持ち帰って2社比較するための事前チェックリスト",
                    "内服薬中心のオンライン診療と、対面で注入治療まで検討できるクリニックの使い分け",
                ],
                "suggested_hooks": {
                    "loss_aversion": "AGAカウンセリングで当日即決して後悔しやすい3つのパターンと、冷静に持ち帰る確認基準。",
                    "concrete_numbers": "医療ローン不要で検討しやすい主要AGAクリニックの「都度払い・定期縛り有無」を比較した。",
                    "myth_busting": "「AGAクリニック＝高額ローン必須」は思い込み。公開料金ベースで内服から比較する手順。",
                    "target_callout": "対面クリニックの営業トークに警戒して相談を迷っている30〜45歳男性向けに比較基準を整理した。",
                },
                "recommended_offer_ids": ["aga_hair_clinic", "aga_gorilla_clinic", "aga_dmm_online"],
                "compliance_notes": [
                    "特定クリニックを名指しで批判・誹謗中傷しない",
                    "契約条件やローン有無は各院公式規定を確認する前提を明記",
                ],
            },
        ],
    },
    "hair_removal": {
        "keyword_seeds": [
            "メンズ 医療脱毛 ヒゲ 比較 30代",
            "ヒゲ脱毛 医療 エステ 違い 総額",
            "ヤグレーザー 痛み 麻酔代 比較",
            "メンズ脱毛 追加料金 キャンセル料 剃毛料",
        ],
        "clusters": [
            {
                "cluster_id": "hr_pain_01",
                "pain_theme": "毎朝のヒゲ剃りとカミソリ負け・青ヒゲで清潔感が損なわれている",
                "target_segment": "30〜45歳営業・管理職（朝の身支度時短と商談時の清潔感を重視）",
                "search_intents": [
                    "ヒゲ脱毛 30代 メリット デメリット 回数",
                    "青ヒゲ 対策 医療脱毛 何回",
                ],
                "reader_emotions": ["夕方の青ヒゲや肌荒れを何とかしたい", "朝の10分を年間単位で短縮できるなら投資価値を検証したい"],
                "common_misconceptions": [
                    "5〜6回の基本コースだけで全員が自己処理ゼロになるという思い込み",
                    "脱毛したら後からヒゲを生やしたくなっても戻せるという誤解",
                ],
                "comparison_axes": [
                    "導入レーザー機種（熱破壊式ヤグ/アレキサンドライト・蓄熱式）",
                    "ヒゲ脱毛基本コースと追加照射の総額目安（要公式確認）",
                ],
                "verification_angles": [
                    "朝のヒゲ剃り時間コストと、医療脱毛の回数目安・追加照射費用の現実ラインを試算",
                    "自己処理が楽になる目安と、将来のデザイン変更不可・硬毛化リスク等のデメリットを併記",
                ],
                "suggested_hooks": {
                    "loss_aversion": "回数目安を知らずにヒゲ脱毛コースを選ぶと追加費用で想定外になりやすいポイントを整理した。",
                    "concrete_numbers": "主要3社のメンズ医療脱毛を「レーザー機種・コース回数・麻酔代」で横並び比較した。",
                    "myth_busting": "「ヒゲ脱毛は5回で完了」という思い込み。濃いヒゲで現実的に確認すべき回数と追加単価。",
                    "target_callout": "毎朝のカミソリ負けと夕方の青ヒゲが気になり始めた30〜40代会社員向けに比較軸をまとめた。",
                },
                "recommended_offer_ids": ["hr_gorilla_clinic", "hr_mens_rize", "hr_shonan_beauty"],
                "compliance_notes": [
                    "効果の完全保証や断定表現は禁止。「自己処理が楽になりやすい（回数・効果に個人差あり）」を使用",
                ],
            },
            {
                "cluster_id": "hr_pain_02",
                "pain_theme": "医療脱毛とエステ脱毛（光脱毛）の違いや総額コストが分からない",
                "target_segment": "初回検討層（安いエステ広告と医療脱毛のどちらを選ぶべきか迷う層）",
                "search_intents": [
                    "メンズ 医療脱毛 エステ脱毛 違い どっち",
                    "ヒゲ脱毛 総額 相場 医療",
                ],
                "reader_emotions": ["安く見えて結局通い続けるハメになる選択を避けたい", "医師が常駐する医療とサロンの違いを客観的に知りたい"],
                "common_misconceptions": [
                    "光脱毛でも医療レーザーと同じ照射出力で永久減毛できるという誤解",
                    "医療脱毛はコース料金以外の追加費用がかからないという思い込み",
                ],
                "comparison_axes": [
                    "医療機関（レーザー照射・医師対応）とエステ（抑毛・減毛ケア）の仕組みの差",
                    "総額コスト（コース＋麻酔＋追加照射）の比較",
                ],
                "verification_angles": [
                    "医療レーザーと光脱毛の違いを「出力・回数目安・痛み・肌トラブル時の医師対応」の4軸で整理",
                    "各クリニックの無料カウンセリングで総額見積もりを取る際の確認チェックリスト",
                ],
                "suggested_hooks": {
                    "loss_aversion": "仕組みの違いを知らずに月額広告だけで選ぶと遠回りしやすいメンズ脱毛の比較基準。",
                    "concrete_numbers": "医療脱毛と光脱毛を「照射方式・痛み対策・医師対応・総額目安」の4軸で比較した。",
                    "myth_busting": "「安い月額プランの方が得」とは限らない。メンズヒゲ脱毛は総額と通院回数で比べるべき理由。",
                    "target_callout": "初めてのヒゲ脱毛で医療とサロンのどちらを予約すべきか迷う30代男性向けに整理した。",
                },
                "recommended_offer_ids": ["hr_shonan_beauty", "hr_mens_rize", "hr_gorilla_clinic"],
                "compliance_notes": [
                    "エステ業界への誹謗中傷を避け、医療行為か否かの制度的違いとして客観的に比較する",
                ],
            },
            {
                "cluster_id": "hr_pain_03",
                "pain_theme": "ヤグレーザー等の痛み・麻酔代・予約の取りにくさが不安",
                "target_segment": "痛み・スケジュール懸念層（土日しか通えず痛みに不安がある層）",
                "search_intents": [
                    "ヒゲ脱毛 ヤグレーザー 痛み 麻酔クリーム 笑気麻酔",
                    "メンズ医療脱毛 土日 予約 取りやすい",
                ],
                "reader_emotions": ["痛すぎて途中で通えなくなるのが怖い", "平日昼しか予約できないプランだと消化できない"],
                "common_misconceptions": [
                    "麻酔を使えば完全に無痛になるという誤解",
                    "どのクリニックも自分で毎回レーザー機種を指定できるという思い込み",
                ],
                "comparison_axes": [
                    "麻酔の種類（麻酔クリーム・笑気麻酔）と都度料金",
                    "全国院数・コース有効期限・土日予約の取りやすさ",
                ],
                "verification_angles": [
                    "痛みが強いとされるヤグレーザーと蓄熱式の違い・麻酔オプション費用の確認ポイント",
                    "出張・残業が多い会社員向けに「照射期限なし／長め」「院移動可否」を比較",
                ],
                "suggested_hooks": {
                    "loss_aversion": "契約後に「痛くて続かない・土日予約が取れない」と後悔しないための事前チェック3点。",
                    "concrete_numbers": "メンズ医療脱毛3社を「麻酔オプション・院数・有効期限」で整理した比較メモ。",
                    "myth_busting": "「麻酔があれば無痛」は期待しすぎ注意。痛み軽減の現実ラインと麻酔代の確認手順。",
                    "target_callout": "痛みに弱く土日しか通えない30〜45歳会社員向けに、医療脱毛クリニックの選び方をまとめた。",
                },
                "recommended_offer_ids": ["hr_gorilla_clinic", "hr_mens_rize", "hr_shonan_beauty"],
                "compliance_notes": [
                    "無痛の断定表現は禁止。痛みの感じ方には個人差があり麻酔相談可と記載",
                ],
            },
            {
                "cluster_id": "hr_pain_04",
                "pain_theme": "追加料金（剃毛料・キャンセル料・照射漏れ対応）で予算オーバーしたくない",
                "target_segment": "コスト管理重視層（急な仕事で予約変更が入りやすい管理職・自営業）",
                "search_intents": [
                    "メンズ脱毛 キャンセル料 無料 クリニック",
                    "医療脱毛 剃毛料 打ち漏れ 再照射 条件",
                ],
                "reader_emotions": ["急な商談でキャンセル料や1回消化を取られたくない", "表に出ない追加費用のルールを先に把握したい"],
                "common_misconceptions": [
                    "コース料金さえ払えば追加費用は一切かからないと思い込んでいる",
                    "当日キャンセルでもペナルティなしだと誤解している",
                ],
                "comparison_axes": [
                    "キャンセル期限・剃毛料・再照射保証の条件差",
                    "男性専用待合室か一般院かの環境差",
                ],
                "verification_angles": [
                    "多忙な会社員が見落としがちな「キャンセル締切」「剃毛ペナルティ」「麻酔代」の比較表",
                    "無料カウンセリングで規約書面を確認する際のチェックポイント",
                ],
                "suggested_hooks": {
                    "loss_aversion": "急な残業で予約変更しがちな会社員がメンズ脱毛で損しやすい「キャンセル・剃毛規定」を整理した。",
                    "concrete_numbers": "コース料金以外で差がつく4つの追加費用項目（麻酔・剃毛・キャンセル・再照射）を比較。",
                    "myth_busting": "「基本料金が安い＝総額が安い」とは限らない。追加費用込みで見たメンズ医療脱毛の比較軸。",
                    "target_callout": "急な予定変更が多い30〜45歳のビジネスパーソン向けに、追加費用ルール重視の選び方をまとめた。",
                },
                "recommended_offer_ids": ["hr_mens_rize", "hr_shonan_beauty", "hr_gorilla_clinic"],
                "compliance_notes": [
                    "キャンセル規定・料金は改定されるため必ず公式サイト・カウンセリング規約で最新確認する旨を明記",
                ],
            },
        ],
    },
    "skincare_d2c": {
        "keyword_seeds": [
            "30代 メンズ スキンケア オールインワン 比較",
            "メンズ スキンケア 乾燥 テカリ 最短 ルーティン",
            "メンズ 美容 D2C 定期縛り 解約 条件",
        ],
        "clusters": [
            {
                "cluster_id": "sc_pain_01",
                "pain_theme": "30代後半から乾燥・テカリ・毛穴・クマが目立ち始めた",
                "target_segment": "30〜45歳会社員（Web会議の画面映り・第一印象を整えたい層）",
                "search_intents": ["30代男性 肌 清潔感 スキンケア 何から"],
                "reader_emotions": ["疲れて老けて見られる印象を無理なく整えたい"],
                "common_misconceptions": ["テカリがあるから保湿は不要だと思い込んでいる"],
                "comparison_axes": ["配合保湿成分と使用感のベタつきにくさ", "2ステップで完結する継続しやすさ"],
                "verification_angles": ["洗顔＋保湿の基本ケアで押さえるべき成分表示とパッチテストの考え方"],
                "suggested_hooks": {
                    "loss_aversion": "皮脂対策だけで保湿を抜くと乾燥テカリを招きやすい30代男性のスキンケア整理。",
                    "concrete_numbers": "朝晩2ステップ・3分で続けやすいメンズ保湿ケアの比較軸を整理した。",
                    "myth_busting": "「高い化粧水を何本も重ねるほど良い」は挫折しやすい。30代男性がまず見るべき基本設計。",
                    "target_callout": "Web会議の画面で肌の乾燥やテカリが気になり始めた30〜40代男性向けに基本をまとめた。",
                },
                "recommended_offer_ids": ["sc_mens_d2c_sample"],
                "compliance_notes": [
                    "化粧品は医薬品ではないため、医薬品的な効能効果の断定表現は厳禁",
                ],
            },
            {
                "cluster_id": "sc_pain_02",
                "pain_theme": "定期縛りや解約しにくいD2C案件を避けたい",
                "target_segment": "通販D2Cに慎重な層（初回価格と2回目以降の継続費を冷静確認したい層）",
                "search_intents": ["メンズ スキンケア 定期便 解約 縛りなし"],
                "reader_emotions": ["初回安くても電話解約しかできないサービスは避けたい"],
                "common_misconceptions": ["初回トライアル価格だけでずっと購入できると誤認する"],
                "comparison_axes": ["初回価格と2回目以降の継続コスト（要公式確認）", "回数縛りの有無とマイページ解約可否"],
                "verification_angles": ["申込前に確認すべき特定商取引法表記・解約締切日のチェックリスト"],
                "suggested_hooks": {
                    "loss_aversion": "メンズ美容D2Cの初回割引で申し込む前に必ず見るべき「2回目価格と解約締切」3項目。",
                    "concrete_numbers": "継続コストで失敗しないために確認すべき3つの契約条件（回数縛り・解約手段・送料）を整理。",
                    "myth_busting": "「初回価格の安さ」だけで選ぶと継続判断がズレやすい。D2C定期の冷静な見方。",
                    "target_callout": "ネット通販の定期購入に警戒心がある30〜45歳男性向けに、申込前チェック基準をまとめた。",
                },
                "recommended_offer_ids": ["sc_mens_d2c_sample"],
                "compliance_notes": ["使用感・肌適合には個人差がある旨と定期条件の公式要確認を明記"],
            },
        ],
    },
}


def _dedupe_preserve_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    output: list[str] = []
    for item in items:
        cleaned = item.strip()
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            output.append(cleaned)
    return output


def _build_custom_keyword_cluster(
    profile_id: str,
    custom_keywords: list[str],
    offer_ids: list[str],
    comparison_axes: tuple[str, ...],
) -> PainCluster:
    topic = custom_keywords[0]
    return PainCluster(
        cluster_id=f"{profile_id}_pain_custom_01",
        pain_theme=f"追加調査キーワード「{topic}」に関する比較・判断軸の整理",
        target_segment="30〜45歳男性（具体的な疑問を事前検証してから行動したい層）",
        search_intents=list(custom_keywords),
        reader_emotions=[
            "広告や口コミの情報がバラバラで客観的な判断基準が欲しい",
            "デメリットや注意点も含めて失敗を避けたい",
        ],
        common_misconceptions=[
            "価格や口コミの一部だけを見て全体条件を確認しないまま判断してしまう",
        ],
        comparison_axes=list(comparison_axes[:2]) or ["総額目安（要公式確認）", "デメリット・解約条件"],
        verification_angles=[
            f"「{topic}」について公式条件・リスク・向いている人の基準を箇条書きで一次整理",
        ],
        suggested_hooks={
            "loss_aversion": f"知らないと損しやすい「{topic}」の事前確認ポイントを3つに整理した。",
            "concrete_numbers": f"「{topic}」について主要候補の条件と注意点を横並びで比較したメモ。",
            "myth_busting": f"「{topic}」でよくある思い込みを、公式条件とデメリット目線で整理してみた。",
            "target_callout": f"「{topic}」を調べていて判断に迷っている30〜45歳男性向けに要点をまとめた。",
        },
        recommended_offer_ids=offer_ids[:3],
        compliance_notes=[
            "効果・実感・副作用には個人差があり、最新料金・条件は公式サイト確認必須と明記",
        ],
    )


def _try_enrich_with_llm(
    report: ResearchReport,
    config: AppConfig,
    llm_callable: Callable[[str], str],
) -> ResearchReport:
    """オプションの Gemini API 連携フックで検証ネタを補強する（失敗時は安全にスキップ）."""
    prompt = (
        f"ジャンル: {report.display_name}\n"
        f"ペルソナ: {report.target_persona_summary}\n"
        f"キーワード: {', '.join(report.keyword_seeds[:5])}\n"
        "薬機法・景表法・医療広告ガイドラインを厳守し（効果断定・根拠なきNo.1・恐怖煽り禁止）、"
        'JSON形式で {"verification_ideas": ["..."], "common_misconceptions": ["..."]} を返してください。'
    )
    try:
        raw_response = llm_callable(prompt)
        text = raw_response.strip()
        if "```json" in text:
            text = text.split("```json", 1)[1].split("```", 1)[0].strip()
        elif "```" in text:
            text = text.split("```", 1)[1].split("```", 1)[0].strip()
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            extra_ideas = [str(x).strip() for x in parsed.get("verification_ideas", []) if str(x).strip()]
            extra_miscon = [str(x).strip() for x in parsed.get("common_misconceptions", []) if str(x).strip()]
            if extra_ideas:
                report.verification_ideas = _dedupe_preserve_order(report.verification_ideas + extra_ideas)
            if extra_miscon:
                report.common_misconceptions = _dedupe_preserve_order(
                    report.common_misconceptions + extra_miscon
                )
            report.generation_mode = "gemini_api_enriched"
    except Exception:
        # 外部API失敗時もパイプラインを止めず決定論的結果へフォールバック（例外内の秘密露出も防ぐ）
        report.generation_mode = "offline_deterministic_fallback"
    return report


def run_research(
    config: AppConfig,
    *,
    profile: str | None = None,
    keywords: list[str] | None = None,
    output_path: Path | str | None = None,
    save: bool = True,
    llm_callable: Callable[[str], str] | None = None,
) -> ResearchReport:
    """指定プロファイルのリサーチを実行し ResearchReport を生成・保存する."""
    target_profile = config.get_profile(profile)
    offers = config.get_offers(target_profile.profile_id)
    offer_ids = [offer.offer_id for offer in offers]
    persona = config.strategy.target_persona

    kb = _PROFILE_KNOWLEDGE_BASE.get(target_profile.profile_id)
    pain_clusters: list[PainCluster] = []
    base_keywords: list[str] = []

    if kb is not None:
        base_keywords = list(kb.get("keyword_seeds", []))
        for item in kb.get("clusters", []):
            # offers_master に存在する案件IDのみ紐付け
            valid_offers = [oid for oid in item.get("recommended_offer_ids", []) if oid in offer_ids]
            if not valid_offers:
                valid_offers = offer_ids[:3]
            pain_clusters.append(
                PainCluster(
                    cluster_id=str(item["cluster_id"]),
                    pain_theme=str(item["pain_theme"]),
                    target_segment=str(item["target_segment"]),
                    search_intents=list(item["search_intents"]),
                    reader_emotions=list(item["reader_emotions"]),
                    common_misconceptions=list(item["common_misconceptions"]),
                    comparison_axes=list(item["comparison_axes"]),
                    verification_angles=list(item["verification_angles"]),
                    suggested_hooks=dict(item["suggested_hooks"]),
                    recommended_offer_ids=valid_offers,
                    compliance_notes=list(item.get("compliance_notes", [])),
                )
            )
    else:
        # 未知のカスタムプロファイルでも strategy.json の main_pains から決定論的に構造化
        for idx, pain in enumerate(target_profile.main_pains, start=1):
            base_keywords.append(f"{target_profile.short_name} {pain[:18]}")
            pain_clusters.append(
                PainCluster(
                    cluster_id=f"{target_profile.profile_id}_pain_{idx:02d}",
                    pain_theme=pain,
                    target_segment=f"{persona.age_min}〜{persona.age_max}歳男性",
                    search_intents=[f"{target_profile.short_name} 比較 失敗回避"],
                    reader_emotions=["失敗や高額請求を避け、冷静に条件比較したい"],
                    common_misconceptions=["広告の表面価格だけで判断してしまう"],
                    comparison_axes=list(target_profile.comparison_axes[:2]),
                    verification_angles=[f"「{pain}」に対する主要案件の条件とデメリットを横並び検証"],
                    suggested_hooks={
                        "loss_aversion": f"知らないと損しやすい{target_profile.short_name}の判断軸を整理した。",
                        "concrete_numbers": f"主要候補の{target_profile.short_name}を料金・条件・デメリットで比較した。",
                        "myth_busting": f"「高い方が安心」とは限らない{target_profile.short_name}の冷静な選び方。",
                        "target_callout": f"{persona.age_min}〜{persona.age_max}歳男性向けに{target_profile.short_name}の比較基準をまとめた。",
                    },
                    recommended_offer_ids=offer_ids[:3],
                    compliance_notes=list(target_profile.required_disclaimers),
                )
            )

    custom_keywords = [k.strip() for k in (keywords or []) if k and k.strip()]
    if custom_keywords:
        pain_clusters.append(
            _build_custom_keyword_cluster(
                target_profile.profile_id,
                custom_keywords,
                offer_ids,
                target_profile.comparison_axes,
            )
        )

    all_keywords = _dedupe_preserve_order(base_keywords + custom_keywords)
    all_misconceptions = _dedupe_preserve_order(
        [m for cluster in pain_clusters for m in cluster.common_misconceptions]
    )
    all_verification_ideas = _dedupe_preserve_order(
        [angle for cluster in pain_clusters for angle in cluster.verification_angles]
    )

    # 4型の冒頭フックバンクを構築（strategy.json の全 hook_types を網羅）
    hook_bank: dict[str, list[str]] = {ht.hook_id: [] for ht in config.strategy.hook_types}
    for cluster in pain_clusters:
        for hook_id, line in cluster.suggested_hooks.items():
            hook_bank.setdefault(hook_id, [])
            if line not in hook_bank[hook_id]:
                hook_bank[hook_id].append(line)

    persona_summary = (
        f"{persona.age_min}〜{persona.age_max}歳男性（{'・'.join(persona.occupations)} / "
        f"年収{persona.annual_income_min_jpy // 10000}〜{persona.annual_income_max_jpy // 10000}万円）"
    )

    report = ResearchReport(
        schema_version="1.0.0",
        generated_at=utc_now_iso(),
        profile=target_profile.profile_id,
        display_name=target_profile.display_name,
        generation_mode="offline_deterministic",
        target_persona_summary=persona_summary,
        keyword_seeds=all_keywords,
        pain_clusters=pain_clusters,
        comparison_axes=list(target_profile.comparison_axes),
        common_misconceptions=all_misconceptions,
        verification_ideas=all_verification_ideas,
        hook_bank=hook_bank,
        active_offer_ids=offer_ids,
        disclaimers=list(target_profile.required_disclaimers),
    )

    if llm_callable is not None:
        report = _try_enrich_with_llm(report, config, llm_callable)

    if save:
        dest = Path(output_path) if output_path is not None else (config.data_dir / "trends_and_pains.json")
        write_json_utf8(dest, report.to_dict())

    return report


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Module 1: リサーチモジュール (trends_and_pains.json 生成)")
    parser.add_argument("--profile", default=None, help="プロファイルID (aga | hair_removal | skincare_d2c)")
    parser.add_argument("--keyword", action="append", default=[], help="追加調査キーワード（複数指定可）")
    parser.add_argument("--output", default=None, help="出力先JSONパス（省略時は data/trends_and_pains.json）")
    return parser


def main(argv: list[str] | None = None) -> int:
    configure_stdio()
    args = _build_parser().parse_args(argv)
    config = load_config(profile=args.profile)
    report = run_research(
        config,
        profile=args.profile,
        keywords=args.keyword,
        output_path=args.output,
        save=True,
    )
    print(
        json.dumps(
            {
                "status": "ok",
                "profile": report.profile,
                "generation_mode": report.generation_mode,
                "pain_clusters_count": len(report.pain_clusters),
                "active_offer_ids": report.active_offer_ids,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
