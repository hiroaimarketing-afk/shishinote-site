"""ジャンルプロファイル別の比較LP・note記事コンテンツ構造定義（薬機法・景表法・医療広告GL準拠）."""

from __future__ import annotations

from dataclasses import dataclass, field

from .loader import OfferSpec, ProfileSpec


@dataclass(frozen=True)
class StepItem:
    step_no: int
    title: str
    duration: str
    detail: str
    checkpoint: str


@dataclass(frozen=True)
class FaqItem:
    question: str
    answer: str


@dataclass(frozen=True)
class OfferDisplayMeta:
    refund_policy: str
    online_delivery: str
    best_for: str
    provider_label: str
    followup_support: str = ""
    procedure_ease: str = ""


@dataclass(frozen=True)
class SelectionAxis:
    title: str
    detail: str


@dataclass(frozen=True)
class PracticeNote:
    title: str
    body: str


@dataclass(frozen=True)
class ProfileEditorialContent:
    eyebrow: str
    hero_title: str
    hero_lead: str
    note_title: str
    stance_points: list[str]
    table_columns: tuple[str, str, str, str, str]
    steps_heading: str
    steps_intro: str
    steps: list[StepItem]
    consultation_checklist: list[str]
    risks_heading: str
    risks_summary: str
    free_medical_care_notice: str
    duration_and_cost_guide: list[str]
    side_effects_list: list[str]
    not_suitable_overview: list[str]
    faqs: list[FaqItem]
    selection_axes: list[SelectionAxis] = field(default_factory=list)
    practice_notes_heading: str = ""
    practice_notes_intro: str = ""
    practice_notes: list[PracticeNote] = field(default_factory=list)
    verdict_heading: str = ""
    verdict_body: str = ""
    verdict_offer_ids: list[str] = field(default_factory=list)
    verdict_reasons: dict[str, str] = field(default_factory=dict)
    verdict_compare_label: str = ""
    verdict_compare_link_text: str = "ココ"
    operator_profile: str = ""
    criteria_title: str = "30〜45歳男性が失敗しにくい比較の軸"
    criteria_desc: str = "広告のキャッチコピーではなく、継続時の総額・相談体制・解約条件といった実務的な基準で横並び比較することが重要です。"
    comparison_title: str = "主要{count}社の条件比較一覧表"
    comparison_desc: str = "料金はすべて参考目安（自由診療・要公式確認）です。まずは条件を俯瞰し、気になる2社程度の公式条件を見比べるのが合理的です。"
    details_title: str = "各クリニックの詳細評価（強み・デメリット・合わない人）"
    faq_title: str = "よくある不安・疑問への回答"


# 案件ごとの比較表向け補足メタデータ（未知案件は安全デフォルトへ自動フォールバック）
OFFER_META_OVERRIDES: dict[str, OfferDisplayMeta] = {
    "aga_dmm_online": OfferDisplayMeta(
        refund_policy="全額返金保証制度あり（適用条件・期限は公式要確認）",
        online_delivery="オンライン完結・24時間診療対応・プライバシー梱包配送（要公式確認）",
        best_for="多忙で夜や早朝にオンライン完結で受診し、まとめ買いも含め比較したい人",
        provider_label="オンライン専門クリニック",
        followup_support="オンラインで再診・相談に対応（要公式確認）",
        procedure_ease="予約〜診察〜配送までオンライン完結・定期便はマイページ管理（要公式確認）",
    ),
    "aga_clinic_for": OfferDisplayMeta(
        refund_policy="全額返金制度あり（初回適用条件・診察要件は公式要確認）",
        online_delivery="オンライン完結可・対面院あり・プライバシー配慮配送（要公式確認）",
        best_for="オンライン診療実績と対面クリニック併設の安心感を両立したい人",
        provider_label="オンライン＋対面クリニック",
        followup_support="オンライン・対面の両方で相談可能（要公式確認）",
        procedure_ease="マイページで定期の休止・解約手続きに対応（要公式確認）",
    ),
    "aga_levcli": OfferDisplayMeta(
        refund_policy="全額返金保証制度あり（条件・対象プランは公式要確認）",
        online_delivery="オンライン完結・最短15分目安診察・無地梱包配送配慮（要公式確認）",
        best_for="オンライン完結の手軽さと長期定期配送時の月額目安を重視する人",
        provider_label="オンライン専門クリニック",
        followup_support="オンラインで再診・相談に対応（要公式確認）",
        procedure_ease="予約〜診察までオンライン完結・最短15分目安（要公式確認）",
    ),
    "aga_hair_clinic": OfferDisplayMeta(
        refund_policy="条件付き返金制度等あり（対象プラン・条件は公式要確認）",
        online_delivery="専用アプリでオンライン＋対面使い分け・プライバシー配慮配送（要公式確認）",
        best_for="副作用フォローや体調管理を重視し、都度払い中心で検討したい人",
        provider_label="AGA専門（オンライン＋対面）",
        followup_support="副作用フォロー・体調管理の相談体制を掲げる（要公式確認）",
        procedure_ease="専用アプリでオンラインと対面を使い分け（要公式確認）",
    ),
    "aga_gorilla_clinic": OfferDisplayMeta(
        refund_policy="返金・解約規約あり（コース別規定は公式要確認）",
        online_delivery="対面通院ベース（男性専門院）・院内処方/相談",
        best_for="男性専用の対面環境で頭皮診断や注入治療も含めて相談したい人",
        provider_label="男性専門・対面クリニック",
        followup_support="対面で頭皮診断・相談が可能（要公式確認）",
        procedure_ease="対面通院ベース・院で予約と処方を完結（要公式確認）",
    ),
    "hr_gorilla_clinic": OfferDisplayMeta(
        refund_policy="中途解約規定あり（法令・院内規約は公式要確認）",
        online_delivery="全国主要都市の男性専門院へ対面通院（ヤグ等複数機種）",
        best_for="濃いヒゲ向けに複数レーザー機種と男性専用空間を重視する人",
        provider_label="男性専門・対面クリニック",
    ),
    "hr_mens_rize": OfferDisplayMeta(
        refund_policy="中途解約規定・硬毛化再照射保証あり（適用条件は公式要確認）",
        online_delivery="全国展開の対面通院（キャンセル料・剃毛料0円目安・要確認）",
        best_for="予約キャンセル料や剃毛料など追加費用の分かりやすさを重視する人",
        provider_label="男性専門・対面クリニック",
    ),
    "hr_shonan_beauty": OfferDisplayMeta(
        refund_policy="中途解約規定あり（照射期限なしコース等・公式要確認）",
        online_delivery="全国多数の院へ対面通院（院移動しやすい・男女共用院あり）",
        best_for="転勤・出張が多く、全国どこでも通いやすい院数とエントリー価格を重視する人",
        provider_label="全国総合・対面クリニック",
    ),
    "sc_mens_d2c_sample": OfferDisplayMeta(
        refund_policy="返金保証・解約締切ルールあり（次回発送前期限は公式要確認）",
        online_delivery="オンライン通販完結・自宅/宅配便受け取り",
        best_for="洗顔＋オールインワンの2ステップで無理なく日常保湿を始めたい人",
        provider_label="オンラインD2Cスキンケア",
    ),
}


def resolve_offer_display_meta(offer: OfferSpec) -> OfferDisplayMeta:
    """案件固有メタデータを返し、未定義案件でも offers_master.json から安全に補完する."""
    if offer.offer_id in OFFER_META_OVERRIDES:
        return OFFER_META_OVERRIDES[offer.offer_id]

    provider_map = {
        "online_clinic": "オンライン専門クリニック",
        "online_and_offline_clinic": "オンライン＋対面クリニック",
        "offline_men_clinic": "男性専門・対面クリニック",
        "offline_general_clinic": "総合・対面クリニック",
        "d2c_skincare": "オンラインD2Cスキンケア",
    }
    provider_label = provider_map.get(offer.provider_type, "提携サービス（要公式確認）")
    online_delivery = (
        "オンライン完結対応・配送条件は公式要確認"
        if offer.online_available
        else "対面来院ベース・通院エリアは公式要確認"
    )
    refund_policy = "返金・解約条件は公式サイトの最新規約を要確認"
    best_for = (
        offer.strengths[0]
        if offer.strengths
        else "公式条件を比較したうえで納得して選びたい人"
    )
    return OfferDisplayMeta(
        refund_policy=refund_policy,
        online_delivery=online_delivery,
        best_for=best_for,
        provider_label=provider_label,
    )


def get_profile_editorial_content(profile: ProfileSpec, offer_count: int) -> ProfileEditorialContent:
    """プロファイルごとの見出し・ステップ・リスク説明・FAQを返す."""
    if profile.profile_id == "aga":
        return ProfileEditorialContent(
            eyebrow="30代の本音AGA体験メモ",
            hero_title=f"AGAの薬って実はどこも大きく変わらない。主要{offer_count}社を本音で比較",
            hero_lead=(
                "処方される軸はだいたいフィナステリドとミノキシジル。"
                "正直、**薬の名前だけで選ぶのはムリがある**と思う。"
                f"私自身の遠回りをもとに、料金・フォロー・手続きの3つで主要{offer_count}社を整理した。"
            ),
            note_title=f"AGA主要{offer_count}社を実体験で本音比較｜料金・解約条件・副作用のリアルメモ",
            stance_points=[
                "薬より条件で比べる：差がつくのは料金・フォロー・手続きの3つ",
                "デメリットも全部書く：副作用・初期脱毛・自由診療のリアルは隠さない",
                "最後は公式で確認：料金や返金条件は動くので、申込前に公式で最新チェック",
            ],
            operator_profile=(
                "30代前半・元コンサル。"
                "24歳で生え際が気になり市販育毛剤に約3万円溶かして手応えなし。"
                "25歳で始めた院は正直、**月1万円超は痛すぎた**、、すぐ挫折。"
                "30歳でオンライン診療に切替え、年間プラン**月約3,000円**（ミノキシジル5mg＋フィナステリド1mg）を継続中。"
                "私の場合は初期脱毛が1ヶ月ちょっと。あくまで個人の体験メモ。"
            ),
            criteria_title="私がクリニック選びで見る3つの軸",
            criteria_desc="派手な広告コピーより、続けられる総額・相談しやすさ・手続きの楽さだけを見る。",
            comparison_title="主要{count}社の料金・条件をざっくり一覧比較",
            comparison_desc=f"ここからは{offer_count}社ぜんぶの比較。結論だけ分かればいい人は上の2社で十分なので、他の選択肢も一通り見比べたい人だけどうぞ（料金は参考目安・自由診療・要公式確認）。",
            details_title="各社のリアルな特徴と合わない人",
            faq_title="勧誘・バレ対策・解約など気になる疑問まとめ",
            verdict_heading="結論から言うと、迷ったらこの2社でいいと思ってます",
            verdict_body=(
                "処方される薬はどの院でも大きく変わらないので、**コスパと手続きの楽さ**で選ぶなら私としてはこの2社で十分だと思ってます。"
                "長く付き合うものだからこそ、**毎月の負担と手間のかからなさ**が合えばそれでOK。"
                "下にリンクを載せておくので、気になったほうから軽く見てみてください。"
            ),
            verdict_offer_ids=["aga_dmm_online", "aga_clinic_for"],
            verdict_reasons={
                "aga_dmm_online": "私が実際に使っているのがここで、年間プラン月約3,000円（ミノキシジル5mg＋フィナステリド1mg）かつ全部オンラインで完結するのがとにかく楽です。",
                "aga_clinic_for": "オンライン診療の実績が多いうえに対面の院もあるので、「直接顔を見て相談したい」という人には安心感があります。",
            },
            verdict_compare_label=f"{offer_count}社ぜんぶをちゃんと比べたい人は [[compare]] から下の比較表で見てください。",
            verdict_compare_link_text="ココ",
            practice_notes_heading="私の実践メモ（続けるコツと副作用の話）",
            practice_notes_intro="あくまで私個人の工夫と感想。医学的な推奨ではなく個人差あり。不安があれば自己判断せず医師に相談を。",
            selection_axes=[
                SelectionAxis(
                    title="総額とコスパ",
                    detail="初月の安さより**2ヶ月目以降の総額**を見る。私が月1万円超で挫折したのもここ。",
                ),
                SelectionAxis(
                    title="アフターフォロー",
                    detail="初期脱毛や**副作用が出たとき、すぐ相談できるか**。続ける前提だから窓口はマジで大事。",
                ),
                SelectionAxis(
                    title="手続きのしやすさ",
                    detail="予約・無地梱包・マイページ解約。忙しいほどこの手軽さが継続を左右する。",
                ),
            ],
            practice_notes=[
                PracticeNote(
                    title="ピルケースを2か所に常備",
                    body=(
                        "**飲み忘れがマジで多かった、、！**"
                        "同じピルケースをカバンと机に二重常備したら一気に習慣化。"
                        "地味に効くのはこれ。"
                    ),
                ),
                PracticeNote(
                    title="睡眠は最低7時間を確保",
                    body=(
                        "24歳頃は睡眠4時間の日もざら、、。"
                        "働き方を見直して最低7時間は寝るようにした。"
                        "薬の前に生活の土台も大事。"
                    ),
                ),
                PracticeNote(
                    title="頭皮マッサージを欠かさない",
                    body=(
                        "頭皮が固くならないよう毎日マッサージしてる。"
                        "あくまで私の習慣で医学的根拠はないけど、毎日触ると変化に気づきやすいのがいい。"
                    ),
                ),
                PracticeNote(
                    title="副作用（性欲減退）とどう向き合ったか",
                    body=(
                        "私の場合は性欲減退が出た。"
                        "正直ちょっと焦ったけど、亜鉛・アルギニン・シトルリンと下半身トレで対処（個人体験で推奨ではない）。"
                        "一人で抱えず、不安なら医師に相談を。"
                    ),
                ),
            ],
            table_columns=(
                "月額料金目安（要公式確認）",
                "診察料目安",
                "全額返金保証・条件",
                "オンライン完結・プライバシー配送",
                "向いている人",
            ),
            steps_heading="オンライン予約〜受け取りの流れ（4つだけ）",
            steps_intro="オンライン診察は話を聞くだけでもOK。費用と副作用に納得できたら進むくらいで気楽に。",
            steps=[
                StepItem(
                    step_no=1,
                    title="Web予約・事前問診",
                    duration="約3〜5分",
                    detail="日時を選んで、気になる部位・既往歴・飲んでいる薬をサクッと入力するだけ。",
                    checkpoint="処方なしで診察料がかかるかだけ先にチェック。",
                ),
                StepItem(
                    step_no=2,
                    title="オンライン診察",
                    duration="約10〜15分",
                    detail="医師が進行度と体調を見て、フィナステリド・デュタステリド・ミノキシジル等の候補と副作用を説明してくれる。",
                    checkpoint="送料込の総額と初期脱毛・副作用のことは遠慮なく聞こう。",
                ),
                StepItem(
                    step_no=3,
                    title="プラン選択・決済",
                    duration="約3分",
                    detail="単月かまとめ買いを選ぶ。正直、**納得できなければ保留でOK**。",
                    checkpoint="マイページで解約できるか、締切日もあわせて確認。",
                ),
                StepItem(
                    step_no=4,
                    title="無地梱包で受け取り",
                    duration="最短当日〜数日",
                    detail="AGAの薬と分かりにくい無地梱包・プライバシー配慮表記で届く。",
                    checkpoint="コンビニ・ロッカー受取できるかと送料は公式で確認。",
                ),
            ],
            consultation_checklist=[
                "今の状態なら予防プランか発毛プランか",
                "2ヶ月目以降の料金・送料・血液検査（任意）込の年額",
                "初期脱毛や副作用が出たときの再診窓口と中止手順",
                "定期便の解約締切日と全額返金保証の条件",
            ],
            risks_heading="始める前に知っておくデメリットと副作用",
            risks_summary="AGA治療は**続ける前提の自由診療**。費用感や初期脱毛を知らずに始めると挫折しやすい。",
            free_medical_care_notice=(
                "AGA治療は保険適用外の自由診療（全額自己負担）。"
                "国内未承認の海外製薬や独自配合薬を扱う院もあるので、"
                "承認状況・入手経路・成分・副作用救済制度の対象可否は診察で確認しておこう。"
            ),
            duration_and_cost_guide=[
                "期間の目安：すぐには変わらない。判断まで3〜6ヶ月以上の継続が目安（個人差あり）。",
                "費用の目安：予防は月数千円台、発毛は月1万円前後〜が多く年間数万〜十数万円（公式要確認）。",
                "やめるとどうなる：AGAは進行性なので、やめると数ヶ月〜1年で元のペースに戻る可能性がある。",
            ],
            side_effects_list=[
                "初期脱毛：開始1〜2ヶ月頃に一時的に抜け毛が増えることがある（私の場合は1ヶ月ちょっと。不安なら医師へ）。",
                "フィナステリド・デュタステリド系：性欲減退、勃起機能低下、肝機能数値の変化、抑うつ感など（個人差あり）。",
                "ミノキシジル内服・外用：動悸、息切れ、むくみ、めまい、多毛症、頭皮のかゆみ・かぶれなど。",
                "持病・併用薬：肝機能障害・心疾患・低血圧・降圧剤服用中、妊活中のパートナーがいる場合は事前申告を。",
            ],
            not_suitable_overview=[
                "最初から対面で頭皮撮影や血液検査を受けたい人",
                "数週間でサッと結果を出したい人",
                "月数千円〜＋送料の固定費が正直きつい人",
                "副作用を医師に相談しながら様子を見るのが面倒な人",
            ],
            faqs=[
                FaqItem(
                    question="無料診察で強引な勧誘とか高額ローンない？",
                    answer=(
                        "主要オンライン院は料金表が公開されていて、対面の高額ローン型とは別物。"
                        "上位プランを提案されても、予算オーバーなら保留でOK。"
                    ),
                ),
                FaqItem(
                    question="家族や会社にバレずに受け取れる？",
                    answer=(
                        "「AGA」「薄毛」と書かない無地梱包や、差出人名の変更に対応する院が多い。"
                        "コンビニ・ロッカー受取できるかは予約前に公式で確認を。"
                    ),
                ),
                FaqItem(
                    question="初期脱毛や副作用が出たらどうする？",
                    answer=(
                        "私の場合は初期脱毛が1ヶ月ちょっと続き、性欲減退も出た。"
                        "動悸・むくみ・だるさを含め、異変が出たら自己判断せず医師に相談しよう。"
                    ),
                ),
                FaqItem(
                    question="市販の育毛剤と処方薬って何が違う？",
                    answer=(
                        "市販の育毛剤は頭皮ケア用の医薬部外品、フィナステリド等は診察が必要な医療用医薬品。"
                        "私も市販に約3万円使って手応えゼロだったので、まず診察で話を聞くほうが早かった。"
                    ),
                ),
                FaqItem(
                    question="定期便の解約や休止に縛りはある？",
                    answer=(
                        "単月の定期便は縛りなしでマイページ解約できる院が多い。"
                        "6・12ヶ月まとめ買いは中途返金不可のこともあるので、締切日と返金条件だけ先に確認しておこう。"
                    ),
                ),
            ],
        )

    if profile.profile_id == "hair_removal":
        return ProfileEditorialContent(
            eyebrow="30〜45歳男性向け｜メンズ医療脱毛 一次条件整理ガイド",
            hero_title=f"メンズ医療脱毛クリニック主要{offer_count}社を比較｜総額目安・追加費用・レーザー機種と注意点を整理",
            hero_lead=(
                "毎朝のヒゲ剃り時間やカミソリ負け・青ヒゲを減らしたい30〜45歳男性向けに、"
                "主要医療脱毛クリニックのコース目安・麻酔やキャンセル料などの追加費用・レーザー機種の違いを整理しました。"
                "痛み・硬毛化リスク・予約混雑などのデメリットも含めて冷静に比較できます。"
            ),
            note_title=f"【30〜45歳男性向け】メンズ医療脱毛主要{offer_count}社をフラット比較｜総額・麻酔代・痛みと予約の注意点まとめ",
            stance_points=[
                "総額視点で比較：コース表記価格だけでなく、麻酔代・剃毛料・キャンセル料・追加照射単価を含めて確認",
                "デメリット併記：レーザー照射の痛み・赤み/毛嚢炎/硬毛化リスク・土日枠の混雑傾向まで隠さず記載",
                "無料カウンセリング活用：肌質・毛量により必要回数が大きく異なるため、契約前に医師・スタッフと回数目安を確認",
            ],
            table_columns=(
                "コース料金目安（要公式確認）",
                "カウンセリング・追加費用",
                "解約・保証条件",
                "院数・通いやすさ・機種",
                "向いている人",
            ),
            steps_heading="無料カウンセリング予約〜診察〜契約・施術までの具体的ステップ",
            steps_intro=(
                "医療脱毛は毛質・肌質・痛みの許容度によって最適な機種や回数計画が変わります。"
                "カウンセリング当日に即決せず、見積もりを持ち帰って他院と比較しても問題ありません。"
            ),
            steps=[
                StepItem(
                    step_no=1,
                    title="公式サイトから無料カウンセリングを予約",
                    duration="所要目安：約3分",
                    detail="希望部位（ヒゲ3部位・ヒゲ全体・全身など）と通いやすい院・日時を選びます。",
                    checkpoint="平日の仕事帰りや土日など、実際に通う時間帯の予約状況を質問できるようメモしておく。",
                ),
                StepItem(
                    step_no=2,
                    title="医師の診察とスタッフによるプラン・費用説明",
                    duration="所要目安：約45〜60分",
                    detail="肌状態・既往歴・日焼け状況の確認後、導入レーザー機種の特徴、必要回数の目安、麻酔代を含めた総額見積もりを確認します。",
                    checkpoint="剃毛料・予約変更期限・コース有効期限・追加照射料金を書面または画面で必ず確認する。",
                ),
                StepItem(
                    step_no=3,
                    title="比較検討のうえ契約・初回施術日の予約",
                    duration="所要目安：当日または後日",
                    detail="見積もりに納得した場合のみ契約します。医療ローンを利用する場合は分割手数料を含めた支払総額を必ず確認してください。",
                    checkpoint="クーリングオフ・中途解約手数料の条件を契約書面で確認する。",
                ),
                StepItem(
                    step_no=4,
                    title="事前シェービング・レーザー照射・アフターケア",
                    duration="施術目安：ヒゲ約15〜30分",
                    detail="前日〜当日に電気シェーバーで剃毛して来院し、必要に応じて麻酔を使用して照射します。施術後は保湿と紫外線対策を徹底します。",
                    checkpoint="赤みやヒリつきが長引く場合は処方薬・再診窓口（無料対応有無）をすぐ利用する。",
                ),
            ],
            consultation_checklist=[
                "希望する仕上がり（青ヒゲ軽減か、自己処理を大幅に減らす水準か）までの想定回数と総額",
                "笑気麻酔・麻酔クリームの1回あたり料金と、毎回使用した場合の追加費用合計",
                "予約キャンセル締切（前日何時まで無料か）と剃毛料の有無",
                "土日祝や平日18時以降の予約の取りやすさ、コース有効期限",
            ],
            risks_heading="契約前に必ず確認すべきデメリット・痛み・肌リスク・自由診療の注意点",
            risks_summary=(
                "医療レーザー脱毛は出力が高い分、エステ脱毛（光脱毛）より少ない回数で減毛を目指しやすい一方、"
                "痛み・肌トラブル・複数回の通院コストが伴う自由診療です。"
            ),
            free_medical_care_notice=(
                "医療脱毛は公的医療保険が適用されない「自由診療（全額自己負担）」です。"
                "使用する医療レーザー機器には国内薬事承認機と未承認機が混在する場合があるため、"
                "各クリニックが導入する機器の詳細・リスク説明はカウンセリング時に医師へ確認してください。"
            ),
            duration_and_cost_guide=[
                "期間・回数の目安：ヒゲは毛根が深く濃いため、自己処理が楽になるまで5〜10回以上（期間目安：約1〜2年）かかるケースが一般的です（個人差あり）。",
                "費用の目安：ヒゲ脱毛コース数万円〜十数万円台に加え、麻酔を毎回利用すると数万円の追加費用が発生する場合があります（最新料金は公式要確認）。",
                "通院間隔：毛周期に合わせて約1〜3ヶ月ごとの通院が必要となり、日焼け直後は照射できない場合があります。",
            ],
            side_effects_list=[
                "照射時の痛み：特にヒゲ（鼻下・あご）へのヤグレーザー照射は強い痛みを感じやすく、麻酔併用を検討する人が多いです。",
                "赤み・腫れ・ヒリつき：照射後に一時的な炎症反応が出ることがあり、冷却や保湿ケアが必要です。",
                "毛嚢炎（もうのうえん）：施術後にニキビ状のブツブツができる場合があります（クリニックの医師診察・薬処方で対応）。",
                "硬毛化・増毛化・やけどリスク：まれに産毛が濃くなる硬毛化や熱傷が生じるリスクがあり、保証制度の有無確認が重要です。",
            ],
            not_suitable_overview=[
                "仕事柄どうしても強い日焼けを避けられない人（照射見送りになる可能性あり）",
                "将来またヒゲを伸ばしたくなる可能性が高い人（医療脱毛後は元に戻しにくい）",
                "1〜2年スパンでの定期通院や、麻酔代込みの総額予算を確保しにくい人",
            ],
            faqs=[
                FaqItem(
                    question="無料カウンセリングに行ったら、その場で必ず契約しないといけませんか？",
                    answer=(
                        "いいえ。無料カウンセリングは見積もり確認と医師診察の場であり、持ち帰って比較検討して問題ありません。"
                        "当日割キャンペーンを案内されることもありますが、麻酔代や予約条件を含め冷静に比較してから判断することをおすすめします。"
                    ),
                ),
                FaqItem(
                    question="ヒゲの医療脱毛はどのくらい痛いですか？麻酔は使うべきですか？",
                    answer=(
                        "痛みの感じ方には個人差がありますが、濃いヒゲは「輪ゴムで強く弾かれるような痛み」と表現されることが多く、"
                        "初回〜数回目は麻酔クリームや笑気麻酔を併用する男性が少なくありません。麻酔の料金は院により異なるため事前に総額へ組み込んでおくと安心です。"
                    ),
                ),
                FaqItem(
                    question="エステ脱毛（光脱毛）と医療脱毛は何が違いますか？",
                    answer=(
                        "医療脱毛は医療機関のみが扱える高出力レーザーを用い、医師・看護師の管理下で毛根組織へアプローチします。"
                        "エステ脱毛は比較的痛みが抑えやすい反面、減毛・抑毛にとどまり回数や期間が長くなりやすいため、濃いヒゲ対策では医療脱毛を比較候補にする30〜40代男性が多いです。"
                    ),
                ),
                FaqItem(
                    question="肌トラブル（赤み・毛嚢炎・硬毛化）が起きたときの追加費用はかかりますか？",
                    answer=(
                        "多くの大手医療脱毛クリニックでは、照射に伴う肌トラブルの診察料や薬代を無料サポート対象としています。"
                        "硬毛化時の再照射保証の有無や適用条件はクリニックごとに異なるため、契約前に規約を確認してください。"
                    ),
                ),
            ],
        )

    # skincare_d2c および将来の追加プロファイル向け汎用テンプレート
    return ProfileEditorialContent(
        eyebrow="30〜45歳男性向け｜メンズスキンケア 一次条件整理ガイド",
        hero_title=f"{profile.display_name}｜成分・継続コスト・定期解約条件と注意点を整理",
        hero_lead=(
            "乾燥・テカリ・毛穴の目立ちが気になり始めた30〜45歳男性向けに、"
            "無理なく続けられるステップ数、初回価格と2回目以降の通常価格、定期解約条件をフラットに整理しました。"
            "化粧品・医薬部外品としての限界や注意点も含めて確認できます。"
        ),
        note_title=f"【30〜45歳男性向け】{profile.short_name}｜初回価格・2回目以降コスト・定期解約条件の注意点まとめ",
        stance_points=[
            "継続コスト重視：初回トライアル価格だけでなく、2回目以降の通常価格と送料・定期縛りの有無を必ず確認",
            "薬機法準拠の現実的評価：化粧品は日々の保湿・清潔感ケアであり、医薬品のような治療目的ではない点を明記",
            "時短ルーティン視点：30〜40代の多忙な朝晩でも継続しやすい2〜3ステップ構成を基準に整理",
        ],
        table_columns=(
            "料金目安（要公式確認）",
            "定期・解約条件目安",
            "返金保証・解約ルール",
            "購入形態・受け取り",
            "向いている人",
        ),
        steps_heading="選び方〜トライアル購入〜肌適合確認・継続判断までのステップ",
        steps_intro=(
            "メンズD2Cスキンケアは初回割引が大きい反面、定期コースの解約締切を見落とすと不要な出費になりやすい点に注意が必要です。"
        ),
        steps=[
            StepItem(
                step_no=1,
                title="2回目以降の価格と解約締切日を確認",
                duration="所要目安：約3分",
                detail="申込前に、回数縛りの有無・次回発送の何日前までに解約連絡が必要か・マイページ手続き可否を確認します。",
                checkpoint="電話のみの解約窓口か、Web/LINE等で完結できるかを事前チェックする。",
            ),
            StepItem(
                step_no=2,
                title="トライアルまたは初回定期を注文",
                duration="所要目安：約3分",
                detail="公式サイトから注文し、初回配送予定日と次回配送予定日をカレンダーにメモしておきます。",
                checkpoint="注文確認メールのマイページURLと解約締切日を控えておく。",
            ),
            StepItem(
                step_no=3,
                title="朝晩の2ステップで2週間ほど使用感を確認",
                duration="確認目安：約2週間",
                detail="洗顔＋保湿（オールインワン等）で刺激感・赤み・ベタつき・乾燥の出方を自分の肌で検証します。",
                checkpoint="赤み・かゆみ・ヒリつきが出た場合は直ちに使用を中止し、必要に応じて皮膚科へ相談する。",
            ),
            StepItem(
                step_no=4,
                title="継続・休止・解約を締切日前に判断",
                duration="所要目安：約2分",
                detail="使用感と月額コストのバランスに納得できれば継続、合わなければ締切日前に手続きを行います。",
                checkpoint="使い切る前でも次回発送締切日の3〜5日前には判断を済ませる。",
            ),
        ],
        consultation_checklist=[
            "初回価格だけでなく、2回目以降の本体価格＋送料の月額コスト",
            "定期購入の回数縛りと、解約・休止の締切日（次回発送〇日前）",
            "アルコール・メントール・香料など自分の肌で刺激になりやすい成分の有無",
        ],
        risks_heading="購入前に確認すべきデメリット・肌トラブルリスク・化粧品の位置づけ",
        risks_summary=(
            "スキンケア製品は日々の清潔感・保湿コンディションを整えるためのものであり、肌質との相性や定期契約条件の確認が欠かせません。"
        ),
        free_medical_care_notice=(
            "化粧品・医薬部外品は医薬品ではなく、疾病の治療や予防を目的とするものではありません。"
            "重度のニキビ・湿疹・かぶれ等の肌症状がある場合は、スキンケア用品での自己対処に頼らず皮膚科専門医を受診してください。"
        ),
        duration_and_cost_guide=[
            "継続期間の目安：保湿による肌コンディションの馴染みを確認するには数週間〜数ヶ月の継続が目安です（使用感には個人差あり）。",
            "費用の目安：初回は1,000〜2,000円台のトライアル設定でも、2回目以降は月3,000〜6,000円前後になるケースが多いため通常価格基準で予算判断してください（最新料金は公式要確認）。",
        ],
        side_effects_list=[
            "肌トラブルリスク：成分との相性により、赤み・かゆみ・刺激感・吹き出物などが生じる場合があります。",
            "過剰ケアの注意点：スクラブや強い洗浄力の洗顔料を過度に使用すると乾燥や皮脂過剰を招くことがあります。",
        ],
        not_suitable_overview=[
            "定期購入の配送サイクル管理や解約手続きを煩わしく感じる人",
            "皮膚科での医療治療レベルの即効性をスキンケア用品に求める人",
        ],
        faqs=[
            FaqItem(
                question="定期購入に回数縛りはありますか？解約しにくくないですか？",
                answer=(
                    "商品ごとに「初回解約可（縛りなし）」のものと「最低〇回継続条件あり」のものが混在します。"
                    "また、解約締切（次回発送の7〜10日前など）を過ぎると次回分が確定するため、申込画面の定期条件欄を必ず事前に確認してください。"
                ),
            ),
            FaqItem(
                question="敏感肌でも使えますか？肌に合わなかった場合はどうすべきですか？",
                answer=(
                    "低刺激設計の製品であっても、すべての人に刺激が起きないわけではありません（個人差あり）。"
                    "最初は少量で試し、赤み・かゆみ・ヒリつきが出た場合は直ちに使用を中止して皮膚科医へ相談してください。"
                ),
            ),
            FaqItem(
                question="化粧品や医薬部外品でどこまでケアできますか？",
                answer=(
                    "洗顔と保湿によって乾燥・テカリを防ぎ、清潔感のある肌印象を整える日常ケアが役割です。"
                    "医薬品ではないため疾病の治療目的ではなく、医療的な改善を希望する場合は皮膚科での相談が適切です。"
                ),
            ),
        ],
    )
