# OCA Learning Data Beta
# Dataset Design Specification

- **Document Version:** 2.0
- **Status:** Draft
- **Project:** OCA Learning Data Beta
- **Scope:** D01〜D12の合意事項および実装要件
- **Related Document:** OCA-Learning-Data-Schema.md

---

## 1. 目的

本書は、OCA Learning Data BetaにおけるRaw Dataの収集・保存・検証・保護・評価・学習データ化に関する設計決定を統合して定義する。

本書はD01〜D12の設計検討で合意した内容を基準とする。個々のフィールドの物理的な型、必須条件、制約およびJSON Schema上の定義は、関連するData Schema Specificationで定義する。

### 1.1 基本方針

1. Raw Dataは特定の学習方式に依存しない。
2. Raw Dataは収集した情報の意味と構造を保持する。
3. Dataset Builderが学習目的に応じてRaw Dataを抽出・変換する。
4. Raw DataはJSONL形式で保存し、1レコードを1行とする。
5. Raw Dataは原則として生成後に変更しない。
6. Raw Dataの変更を許可する例外は、機密情報の削除処理に限定する。
7. 通常の修正では元レコードを変更せず、修正版レコードを新規作成する。
8. データ品質検証と学習データ採用判定を分離する。
9. Schema、Validator、評価基準、Privacy Filter、Dataset Selection Criteria、Dataset BuilderのVersionを独立して管理する。
10. Raw Dataおよび関連する実行時データはGitの追跡対象外とする。
11. 原則としてローカル環境でデータを管理し、外部サービスへ自動アップロードしない。
12. 設計・実装・テストで矛盾や不足が発見された場合は、関連する仕様も修正する。

## 2. Raw Dataの構成

Raw DataはSessionを管理単位とし、以下の5種類のレコードで構成する。

| ID | Record | 責務 |
|---|---|---|
| R00 | Session Context | Session成立前の対話、Confirmed Prompt、Session共通情報 |
| R01 | Session | Sessionの開始・終了状態およびGit情報 |
| R02 | Model Interaction | LLMへの入力、LLM応答、Tool実行結果を含む相互作用履歴 |
| R03 | Interpretation | OCAが生成した要件・制約・タスク等の構造化された解釈 |
| R04 | Evaluation | Session全体の最終成果物に対する人間の評価 |

### 2.1 共通項目

R00〜R04のすべてに、以下の共通項目を保持する。

| Field | Description |
|---|---|
| `record_id` | レコード固有ID |
| `session_id` | 所属SessionのID |
| `record_created_at`| *** |
| `correction_of_record_id` | *** |
| `logical_schema_version` | Logical Schema Version |
| `physical_schema_version` | Physical Schema Version |
| `oca_version` | OCA Version |
| `collector_version` | DataCollector Version |
| `environment` | 実行環境情報 |

共通項目はR00だけに集約せず、各レコードに保持する。

### 2.2 レコードの生成数

通常レコードの生成数は、以下のとおりとする。

| Record | 通常レコードの生成数 |
|---|---|
| R00 | Sessionごとに1レコード |
| R01 | Sessionごとに1レコード |
| R02 | Session内のModel Interactionごとに生成。複数レコードを許容する |
| R03 | Session内のInterpretationごとに生成。複数レコードを許容する |
| R04 | Session全体の最終評価として、最大1レコード |

ここでいう生成数は、修正版ではない通常レコードの生成数を示す。

修正版レコードは通常レコードとは別枠で追加できる。修正版の追加によって、通常レコードの生成数制限を超えたものとは扱わない。

R00〜R04のすべてについて、修正版レコードの作成を許容する。修正版の作成数および修正履歴の管理方法は、3.4 D04で定義する。

Learning ModeがNoneの場合はLearning Dataを収集せず、R00〜R04を生成しない。

### 2.3 Raw Dataの学習方式非依存性

Raw Dataは、SFT、LoRAなど特定の学習方式に最適化した構造にしない。

収集時点では情報の意味と関連関係を保持し、学習方式に応じた変換はDataset Builderで実施する。

---

## 3. D01〜D06：共通構造・型・ID・Schema

### 3.1 D01：共通項目

R00〜R04のすべてに、2.1で定義した共通項目を保持する。

共通項目とレコード固有項目は、論理定義上分離して管理する。物理Schemaでは共通定義を再利用できる構造とする。

### 3.2 D02：データ型

JSONの基本型は以下とする。

| データ性質 | JSON型 |
|---|---|
| ID・Version・Status・Mode | string |
| 日時 | string |
| 自由記述 | string |
| 単一構造データ | object |
| 複数構造データ | array of object |
| 整数 | integer |
| 小数 | number |
| 真偽値 | boolean |

日時はISO 8601形式とする。

#### R00：Session Context

- `created_at`
- `learning_mode`
- `initial_request`
- `pre_session_interactions`
- `confirmed_prompt`

#### R01：Session

- `status`
- `started_at`
- `completed_at`
- `interruption_reason`
- `baseline_commit_sha`
- `final_commit_sha`

#### R02：Model Interaction

- `previous_record_id`
- `created_at`
- `request_messages`
- `tool_definitions`
- `response`
- `tool_results`
- `tool_errors`
- `intermediate_evaluation`

`response`には以下を含む。

- `content`
- `tool_calls`
- `thinking`

モデルによる応答フィールドの差異を許容する。ただし、保存対象となる情報の意味と構造を保持する。

#### R03：Interpretation

- `previous_record_id`
- `source_response_record_id`
- `requirements`
- `constraints`
- `tasks`
- `assumptions`
- `ambiguities`
- `created_at`
- `intermediate_evaluation`

#### R04：Evaluation

- `result`
- `evaluation_criteria_version`
- `evaluated_at`
- `comments`
- `evaluator`

`evaluator`は評価主体の種別を識別する。許容する評価主体はUserおよびAdministratorのみとする。

### 3.3 D03：必須・NULL許容

Schemaで定義された項目は原則すべて必須とする。

値が存在しない場合も項目を省略せず、NULLまたは空配列で表現する。

| 表現 | 意味 |
|---|---|
| `[]` | 該当要素が存在しない |
| `null` | 未確定・未評価・条件上設定できない |
| 項目省略 | 原則としてSchema違反 |

配列型はNULL不可とし、要素がない場合は`[]`とする。

ただし、intermediate_evaluationは未評価状態をNULLで表現するため、
配列型であってもNULLを許容する例外とする。
評価済みの場合は1件以上の評価オブジェクトを持つ配列とする。

#### 共通項目

| `record_created_at`| 必須・NULL不可 |
| `correction_of_record_id` | 通常NULL・修正版必須 |

その他は必須・NULL不可。

#### R00

| Field | Nullable |
|---|---|
| `created_at` | No |
| `learning_mode` | No |
| `initial_request` | No |
| `pre_session_interactions` | No |
| `confirmed_prompt` | Yes |

#### R01

以下はすべて必須とする。Session終了前の状態や該当情報が存在しない場合はNULLを許容する。

- `status`
- `started_at`
- `completed_at`
- `interruption_reason`
- `baseline_commit_sha`
- `final_commit_sha`

確定保存されるR01の`status`はNULLではなく、以下のいずれかとする。

- `Completed`
- `AbnormalEnded`
- `Interrupted`

#### R02

| Field | Nullable |
|---|---|
| `previous_record_id` | Yes |
| `created_at` | No |
| `request_messages` | No |
| `tool_definitions` | No |
| `response` | No |
| `tool_results` | No |
| `tool_errors` | No |
| `intermediate_evaluation` | Yes |

Toolを使用しなかった場合、`tool_results`および`tool_errors`は空配列とする。

#### R03

| Field | Nullable |
|---|---|
| `previous_record_id` | Yes |
| `source_response_record_id` | Yes |
| `requirements` | No |
| `constraints` | No |
| `tasks` | No |
| `assumptions` | No |
| `ambiguities` | No |
| `created_at` | No |
| `intermediate_evaluation` | Yes |

#### R04

| Field | Nullable |
|---|---|
| `result` | No |
| `evaluation_criteria_version` | No |
| `evaluated_at` | No |
| `comments` | Yes |
| `evaluator` | No |

R04はユーザーまたはユーザーの管理者がSession全体の最終成果物を評価した場合にのみ生成する。

### 3.4 D04：ID仕様

#### Session ID

Session IDにはUUID v7を使用する。

#### Record ID

Record IDはレコード種別のPrefixとUUID v7を組み合わせる。

```text
R00_<UUIDv7>
R01_<UUIDv7>
R02_<UUIDv7>
R03_<UUIDv7>
R04_<UUIDv7>
```

#### 一意性

- `session_id`は全Datasetを通じて一意とする。
- `record_id`は全Datasetを通じて一意とする。

#### ID発行

1. UUID v7を生成する。
2. 既存Datasetを含む全データのIDと重複確認する。
3. 重複がなければ採用する。
4. 重複があれば再発行する。

複数プロセスによる同時発行でも、検査と登録の競合が発生しないようにする。単一プロセス内のスレッドロックだけでは、複数プロセス間の一意性を保証できない。

#### previous_record_id

- R02またはR03のRecord IDを参照する。
- Session内の最初のR02/R03ではNULLとする。
- 参照先は実在しなければならない。
- 参照先は同一Sessionに属さなければならない。
- 参照先は現在のレコードより前のレコードでなければならない。

`previous_record_id`は通常のR02/R03レコードの処理順序を管理する。
修正版レコードの代替関係は`correction_of_record_id`で管理し、両者の責務を混同してはならない。

修正版レコードの生成によって、既存の`previous_record_id`による処理順序チェーンを変更してはならない。

#### source_response_record_id

- R02のRecord IDのみを参照する。
- 対応するR02が存在しない場合はNULLとする。
- 参照先は実在し、同一Sessionに属さなければならない。

#### correction_of_record_id

`correction_of_record_id`は、修正版レコードが直接修正する対象となるレコードのIDを示す。

R00〜R04のすべてのレコード種別について、修正版レコードの作成を許容する。

修正版レコードには以下のルールを適用する。

- 通常レコードには本項目を通常はNULL、省略禁止。
- 修正版レコードでは必須とする。
- 修正版は通常レコードとは別の新しい`record_id`を持つ独立したRaw Dataレコードとする。
- 参照先は実在すること。
- 参照先と修正版のレコード種別は一致すること。
- 参照先と修正版は同一Sessionに属すること。
- 自身を修正元として参照してはならない。
- 修正元への参照関係に循環を作ってはならない。
- 修正元レコードは削除・上書きせず、Raw Data上に保持する。

修正元レコード1件に対して、直接の修正版レコードは最大1件とする。同一の修正元から複数の修正版を作成する分岐は禁止する。

修正版をさらに修正する場合は、直前の修正版を新たな修正元として指定する。これにより、修正履歴は以下のような線形構造とする。

```text
A → B → C

A：最初の通常レコード
B：Aを修正したレコード
C：Bを修正したレコード
```

修正版の生成日時は、修正版レコード自身の生成日時をcreated_atに記録する。修正元レコードの生成日時は変更しない。
修正版レコードの学習時の扱い
Dataset Builderは、通常のR02/R03処理順序チェーンを走査する前に、Raw Data内の修正版レコードを調査し、修正元と修正版の関係を解決する。

修正履歴ごとに、修正関係をたどってLatestの修正版を特定する。

その後、通常のR02/R03処理順序チェーンを走査し、通常チェーン上のレコードが修正元に該当する場合は、その修正元をLatestの有効な修正版に置き換えて出力する。

以下のルールを適用する。
- 修正元レコードはRaw Data上に保持する。
- 修正元に有効な修正版が存在する場合、通常の学習Datasetでは修正元を有効版の代わりに採用しない。
- 修正版は修正元の代替候補として扱う。
- 修正版レコード自体は通常のR02/R03処理順序チェーンの走査対象に含めない。
- 修正版の生成日時やJSONL上の追記位置を、通常のR02/R03処理順序の判定に使用しない。
- 修正元とその有効な修正版を、同一Datasetに重複採用してはならない。
- 修正版の採用可否は、通常のDataset Selection Criteriaに従って判断する。
- 修正版であることだけを理由に、無条件で採用してはならない。
修正版の参照関係に異常がある場合、該当する修正版系列を正常な学習対象として扱ってはならない。

#### 修正版レコードの選択

Dataset Builderは、通常のR02/R03処理順序チェーンを走査する前に、修正版レコード群を調査し、`correction_of_record_id`による修正関係を解決する。

修正関係をたどり、各修正履歴のLatestの有効版を特定する。

その後、通常のR02/R03処理順序チェーンを走査する。

通常チェーン上のレコードが修正元に該当する場合は、修正元の代わりにLatestの有効な修正版を出力する。

修正版レコード自体は通常チェーンの走査対象に含めない。修正版の生成日時やJSONL上の追記位置を、通常チェーンの順序判定に使用してはならない。

修正元と有効な修正版を同一Datasetに重複採用してはならない。

修正版の採用可否は通常のDataset Selection Criteriaに従って判断する。修正版であることだけを理由に無条件で採用してはならない。

修正版の参照関係に異常がある場合、該当する修正版系列を正常な学習対象として扱ってはならない。

#### 修正版レコードの学習時の扱い

Dataset Builderは、修正版レコードが存在する場合、修正元レコードを通常の学習対象から除外し、修正版レコードを代替として扱う。

- 修正元レコードはRaw Data上に保持するが、通常の学習Datasetには採用しない。
- 修正版レコードは、修正元レコードの代替として採用候補にする。
- 修正版がさらに修正された場合は、同じ規則を適用する。
- 修正元レコードとその有効な修正版を、同一の学習Datasetに重複採用してはならない。
- 修正版の生成日時は、通常のR02/R03処理順序の判定に使用しない。

修正版の採用可否は、通常のDataset Selection Criteriaに従って判断する。

### 3.5 D05：時系列・順序

R02/R03の正規の順序は`previous_record_id`によって管理する。

- Sequence番号は追加しない。
- `created_at`はRaw Dataレコードの生成日時を示す。
- UUID v7および`created_at`を厳密な順序保証に使用しない。
- 同一時刻のレコードを許容する。
- OS時刻の逆転・ズレを許容する。
- 時刻の逆転は品質上のWarningとし、順序判定の根拠にはしない。

Session内のR02/R03は単一のLinked Listを構成する。

1. 最初のR02/R03は`previous_record_id = null`。
2. 2件目以降は直前のR02/R03を参照する。
3. 各レコードは直前のレコードを1つだけ参照する。
4. 循環参照は禁止する。
5. 複数の順序チェーンは禁止する。
6. 最後のレコードから逆方向にたどることで全順序を復元できること。

### 3.6 D06：Schema定義形式

MarkdownとJSON Schemaを併用する。

| 形式 | 責務 |
|---|---|
| Markdown | 論理的な意味、設計意図、制約、運用ルール |
| JSON Schema | 物理構造、型、必須条件、値制約 |

JSON Schema Draft 2020-12を採用する。

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema"
}
```

#### JSON Schemaの構成

- R00〜R04を単一のJSON Schemaファイルで管理する。
- `$defs`に各レコード定義を置く。
- 共通項目も共通定義として管理する。
- 最上位の`oneOf`でR00〜R04のいずれかに適合することを検証する。
- レコード種別はRecord IDのPrefix等を利用して識別できるようにする。
- `additionalProperties`の扱いを明示し、意図しない項目の混入を検証する。

#### 保存先

```text
OllamaToolCallingMvp/
└── learning_data/
    └── schemas/
        └── physical/
            └── v1.0.0/
                └── raw_data.schema.json
```

#### Physical Schema Version

Semantic Versioningを採用する。

| 変更 | Version |
|---|---|
| 互換性を破る構造変更 | MAJOR |
| 既存データを受け入れたまま許容範囲を拡張 | MINOR |
| 検証対象の許容範囲に影響しない修正 | PATCH |

JSON Schemaを物理構造の正規定義とする。MarkdownとJSON Schemaの記述に矛盾があってはならない。

---

## 4. D07：JSONL保存構造

### 4.1 保存単位

Sessionごとに1つのJSONLファイルを作成する。

### 4.2 ディレクトリ構造

```text
data/
└── raw/
    └── YYYY/
        └── MM/
            └── DD/
                └── <session_id>.jsonl
```

- 年・月・日でディレクトリを分割する。
- ファイル名はSession IDとする。
- 日付はSession受付日を基準とする。
- Session終了時に日付ディレクトリを変更しない。

日付ディレクトリに使用するタイムゾーンは実装仕様で明確にする。

### 4.3 JSONL書き込み

- 1レコードを1行のJSONオブジェクトとして保存する。
- UTF-8を使用する。
- 1レコードのJSONシリアライズを完了してから追記する。
- 既存行を書き換えない。
- 書き込み失敗は呼び出し元に通知する。
- 不完全な末尾レコードを検出できるようにする。
- 不完全な末尾レコードを自動削除・修復しない。

データの永続性をどの段階まで保証するか、`flush`とOSの永続化処理を含む詳細は実装仕様で定義する。

JSONLの物理的な行順は追記順を示すものであり、
Session内の論理的な処理順序を保証するものではない。
R02/R03の論理的な順序はprevious_record_idによって復元する。

修正版レコードは新しいRaw Dataレコードとして追記する。
修正版の物理的な追記位置および`created_at`は、修正版自身の生成時点を示すものであり、修正元レコードの生成時系列や通常の処理順序を変更するものではない。

### 4.4 Raw Dataの不変性

Raw Dataは原則として生成後変更不可とする。

通常の修正・訂正・内容更新では、既存レコードを変更してはならない。

修正が必要な場合は、以下の手順とする。

1. 元レコードを保持する。
2. 修正版レコードを新規作成する。
3. 修正版に`correction_of_record_id`を設定する。
4. Validatorで修正元への参照整合性を検証する。

**例外は機密情報の削除処理のみとする。**

機密情報の削除が必要な場合に限り、既存Raw Dataの該当箇所を削除またはマスキングすることを許可する。

機密情報削除の実施履歴には、削除対象の秘密情報そのものを記録してはならない。

### 4.5 Git追跡対象外

Raw DataはGitの追跡対象外とする。

- `.gitignore`に保存対象ディレクトリを追加する。
- 既にGitで追跡されていないことを確認する。
- Raw Data、Quarantine、Recovery用Session State、各種Report、生成済みDatasetなど、実行時に生成されるデータを誤ってCommitしない。
- `.gitignore`に記載しただけで、既に追跡されているファイルが自動的に追跡解除されるとはみなさない。

---

## 5. D08：Evaluation構造

評価はOCAのファインチューニングに利用する人間の評価データである。

**OCA自身に評価を実施させない。**

評価主体は以下に限定する。

- User
- Administrator（ユーザーの管理者）

OCA、LLM、DataCollector、Validator、Dataset Builderを評価主体として扱ってはならない。

### 5.1 中間評価

R02およびR03に対する中間評価を、それぞれのレコード内に保持する。

`intermediate_evaluation`は単一の評価オブジェクトではなく、評価オブジェクトの配列とする。

```json
{
  "intermediate_evaluation": [
    {
      "evaluator": "User",
      "evaluated_at": "2026-12-20T12:00:00+09:00",
      "evaluation_criteria_version": "1.0.0",
      "scores": {},
      "comments": null
    },
    {
      "evaluator": "Administrator",
      "evaluated_at": "2026-12-20T12:10:00+09:00",
      "evaluation_criteria_version": "1.0.0",
      "scores": {},
      "comments": "..."
    }
  ]
}
```

各評価オブジェクトは、独立した評価として扱う。

評価主体の種別は`User`または`Administrator`とする。評価者の実名や個人識別情報を保存することは本仕様では要求しない。

保存済みR02またはR03へ中間評価を追加する場合、既存レコードの`intermediate_evaluation`配列を変更してはならない。

追加評価は、対象レコードの修正版を作成して記録する。

1. 修正元の全項目を複写する
2. 新しい`record_id`を発行する
3. `correction_of_record_id`に修正元の`record_id`を設定する
4. `record_created_at`に修正版の生成日時を設定する
5. 既存の評価オブジェクトを変更せず、新しい評価オブジェクトを配列の末尾へ追加する
6. 修正版をJSONLへ追記する

対象レコードが未評価で、`intermediate_evaluation`がnullの場合は、１件の評価オブジェクトを持つ配列に置き換える

同一の評価主体が複数回評価することも許容する。その場合は、評価のたびに新しい修正版を作成し、過去の評価オブジェクトを保持する

Dataset Builderは修正履歴をたどり、Latestの修正版に含まれる評価オブジェクト群を有効な中間評価として扱う。

### 5.2 R02の評価項目

- `correctness`
- `completeness`
- `instruction_compliance`
- `consistency`
- `tool_selection`
- `tool_execution`

### 5.3 R03の評価項目

- `correctness`
- `completeness`
- `instruction_compliance`
- `consistency`

### 5.4 評価尺度

各評価項目は0〜5の整数とコメントを持つ。

| Score | 意味 |
|---|---|
| 0 | 評価対象として成立していない、または完全に不適切 |
| 1 | 重大な問題がある |
| 2 | 複数の重要な問題がある |
| 3 | 一部問題はあるが概ね成立している |
| 4 | 軽微な問題のみ |
| 5 | 要求を十分に満たしている |

未評価の項目はNULLとする。

評価対象外かどうかはEvaluation Criteria Versionおよび対象種別に基づいて判断する。

### 5.5 中間評価のメタデータ

各評価オブジェクトは以下を保持する。

- `evaluator`
- `evaluated_at`
- `evaluation_criteria_version`
- `scores`
- `comments`

複数の評価主体による評価を、同一レコード内に保持できる構造とする。

### 5.6 最終評価（R04）

R04はSession全体の最終成果物に対する人間の評価を保持する。

| Field | 内容 |
|---|---|
| `result` | Pass / Fail |
| `evaluation_criteria_version` | 評価基準Version |
| `evaluated_at` | 評価日時 |
| `comments` | 評価理由・補足 |
| `evaluator` | User / Administrator |

- Pass：ユーザーの要求・目的を満たした。
- Fail：ユーザーの要求・目的を満たさなかった。
- 評価未実施の場合はR04を生成しない。

最終評価と中間評価は独立して保存する。中間評価から最終評価を自動算出しない。

### 5.7 Learning Modeとの関係

| Learning Mode | 評価方針 |
|---|---|
| None | Learning Dataを収集しない |
| ResultOnly | 中間評価を取得せず、最終評価のみ取得する |
| All | 中間評価および最終評価を取得できる |

ResultOnlyで中間評価が存在しないことを不備として扱わない。

---

## 6. D09：Validator

Validatorは必須実装コンポーネントである。

Raw Dataの品質・構造・参照関係・Lifecycle・意味的整合性を検証する。

Dataset Builderによる学習価値の判定とは責務を分離する。

### 6.1 検証レベル

| Level | 対象 | 検証内容 |
|---|---|---|
| L1 | Record | JSON構文、型、必須項目、値制約 |
| L2 | Session | ID参照、Session一致、重複、順序チェーン |
| L3 | Session全体 | Lifecycle、生成条件、意味的整合性 |

- L1はJSON Schema Draft 2020-12を利用する。
- L2およびL3はPython側のValidatorで実施する。

### 6.2 検証タイミング

1. Raw Data保存前：L1。
2. Session終了時：L2・L3。
3. Dataset Builder読み込み時：L1・L2・L3。

未完了Sessionであること自体をSchema違反として扱わない。Session状態に応じて検証条件を切り替える。

### 6.3 Privacy Filterとの処理順序

保存前の処理順序は以下とする。

```text
Raw Data Candidate
       |
       v
  Privacy Filter
       |
       v
Masked / Sanitized Data
       |
       v
Schema Validator (L1)
       |
   +---+---+
   |       |
 Pass    Failure
   |       |
   v       v
 JSONL   Quarantine
```

Privacy Filterによるマスキング・除去を行った後のデータをL1で検証する。

マスキングによって構造や型が壊れた場合も、L1で検出する。

Privacy Filterの検出漏れがあり得るため、保存データに機密情報が残存する可能性をゼロとみなしてはならない。

### 6.4 検証失敗時の分類

| Classification | 例 | 対応 |
|---|---|---|
| Critical | JSON構文不正、ID重複、必須項目欠落 | 保存拒否またはQuarantine |
| Error | 参照先不存在、Session不一致、順序チェーン破損 | 正常データとして採用しない |
| Warning | Timestamp逆転、軽微な不整合 | 保存許可・警告記録 |

L1に失敗したデータは通常のRaw Dataに混入させない。

L2/L3に失敗したSessionのRaw Dataは保持するが、正常なSessionデータとして扱わない。重大な問題を持つデータは通常の学習データから除外する。

調査・改善目的での利用は許容する。

ValidatorはRaw Dataを自動修正・削除しない。

### 6.5 Validation Report

Validation ReportはRaw Dataとは別に保存する。

最低限、以下を保持する。

- Session ID
- 検証日時
- Validator Version
- Schema Version
- 検証結果
- 検出した問題の一覧

### 6.6 Quarantine

L1の構造検証に失敗した入力はQuarantine領域へ隔離する。

```text
data/
├── raw/
├── quarantine/
└── validation_reports/
```

Quarantineされたデータを正常なRaw Dataとして扱ってはならない。

### 6.7 Validatorの必須実装責務

| Component | Responsibility |
|---|---|
| Schema Validator | JSON Schemaによる構造検証 |
| Reference Validator | ID・参照整合性検証 |
| Lifecycle Validator | Session状態・生成条件の検証 |
| Semantic Validator | 意味的整合性検証 |
| Dataset Validator | Dataset全体の検証 |
| Validation Report Generator | 検証結果の出力 |
| Quarantine Handler | 不正入力の隔離 |
| Test Suite | 正常系・異常系・境界値テスト |

これらを8つの独立クラスにする必要はない。責務が明確に分離されていることを必須とする。

---

## 7. D10：Privacy・機密情報

### 7.1 収集原則

学習・評価に必要な情報のみを収集する。

LLMに渡された情報であっても、機密情報を無条件に保存してはならない。

### 7.2 保存禁止情報

以下の認証情報はRaw Dataに保存しない。

- パスワード
- API Key
- Access Token / Refresh Token
- 秘密鍵
- Session Cookie
- 認証情報を含む接続文字列
- その他のアクセス認証情報

保存前に検出し、マスキングまたは除去する。

### 7.3 個人情報

個人情報は原則として除外する。

学習目的上必要な場合のみ、必要最小限の情報を保存する。

氏名、住所、電話番号、メールアドレス等を無条件に保存してはならない。

### 7.4 環境情報

保存可能な情報：

- OS種類・Version
- Python Version
- OCA Version
- モデル識別情報
- GPU種類など必要なハードウェア情報

原則として保存しない情報：

- OSユーザー名
- ホームディレクトリの絶対パス
- IPアドレス
- MACアドレス
- デバイス固有ID
- 不要な環境変数値

### 7.5 Privacy Filter

Privacy FilterはRaw Data保存前に機密情報を検出し、マスキングまたは除去する。

必須実装対象：

- 認証情報検出
- 個人情報検出
- マスキング・除去
- Privacy Filter Version管理
- Privacy Report生成
- 検出・マスキングの自動テスト

### 7.6 Privacy Report

Privacy Reportには以下を記録する。

- Session IDまたはRecord ID
- 処理日時
- Privacy Filter Version
- 対象フィールド
- 処理結果

秘密情報そのもの、復元可能な値、秘密情報を推測できる内容を記録してはならない。

### 7.7 Raw Data削除の例外

Raw Dataは原則不変とする。

ただし、**機密情報の削除処理に限り、既存Raw Dataの変更を許可する。**

この例外は機密情報の削除・マスキングに限定し、通常の修正・訂正・内容更新には適用しない。

機密情報削除の実施履歴を管理する場合も、削除対象の秘密情報そのものを履歴に残してはならない。

### 7.8 保存・アクセス制御

- Raw Dataはローカル保存を基本とする。
- Raw Dataおよび関連実行データはGitの追跡対象外とする。
- 外部サービスへの自動アップロードは禁止する。
- 必要なプログラムのみが読み取る構成にする。
- Dataset BuilderによるRaw Dataの自動削除は禁止する。
- 保存期間は一律に設定せず、ユーザーが管理する。

---

## 8. D11：Session Lifecycle・Recovery

### 8.1 Session状態

Sessionの内部状態は以下とする。

| State | 意味 |
|---|---|
| Pending | Session受付済み・開始前 |
| Running | Session実行中 |
| Completed | 正常終了 |
| AbnormalEnded | 予期しない障害による終了 |
| Interrupted | 意図的な中断またはSession不成立 |

状態遷移は以下とする。

```text
Pending
   |
   v
Running
   |
   +------> Completed
   |
   +------> AbnormalEnded
   |
   +------> Interrupted
```

PendingおよびRunningは内部Lifecycle管理上の状態である。

Raw Dataとして確定保存されるR01の`status`は、以下の終端状態のみとする。

- `Completed`
- `AbnormalEnded`
- `Interrupted`

### 8.2 Session開始

- Session IDを発行する。
- R00をメモリ上で初期化する。
- R01の情報をメモリ上で初期化する。
- Session StateをRecovery用に永続化する。
- Sessionの状態を管理する。

R00は受付時点ではRaw Dataとして保存しない。

### 8.3 R00の保存

R00はSession受付時にメモリ上で初期化し、Session成立前の対話やConfirmed Prompt等の情報を更新する。

**R00はSession終了時に確定し、Raw Dataとして一度だけ保存する。**

### 8.4 R01の保存

R01はSession開始時にメモリ上で初期化し、Session終了時に最終状態を確定してRaw Dataとして保存する。

保存時の`status`はCompleted、AbnormalEnded、Interruptedのいずれかとする。

### 8.5 R02/R03の保存
#### R02

R02は、１回のLLM呼び出しを１つの通常レコードとして管理する。

1. LLM応答を受信した時点で、初期版R02を保存する
2. 初期版には、入力messages、Tool定義、LLM応答、および保存前に取得した中間評価を含める
3. LLM応答にTool Calling要求が含まれない場合は、`tool_results = []`,`tool_errors = []`として初期版を最終版とする
4. Tool Calling要求が含まれる場合、初期版の`tool_results`,`tool_errors`は空配列とする。この状態は「Tool結果が未確定」であることを示す
5. すべてのTool Calling要求について、実行結果、LLMへ返されたエラー、または実行されなかった理由が確定した時点で、修正版R02を作成する
6. 修正版R02には、確定した`tool_results`、`tool_errors`、およびその時点で取得済みの中間評価を含める
7. 修正版R02を保存した後に中間評価が追加された場合は、さらに新しい修正版R02を作成する

通常チェーン上の次レコードは、修正版R02ではなく、初期版R02の`record_id`を`previous_record_id`として参照する。Dataset Builderは通常チェーンを走査する前に修正関係を解決し、初期版R02の位置でLatestの修正版を出力する。

Sessionが異常終了または中断し、Tool結果の一部だけが確定している場合は、確定済みの結果を含む修正版R02を保存する。未確定のTool Calling要求は、対応する結果またはエラーが存在しないものとして扱う。

LLM応答を受信する前にプロセスが停止した場合、そのLLM呼び出しに対応するR02は保存されない。この喪失は許容し、Recovery時にR02を推測して再作成してはならない。

Tool実行中にプロセスが停止した場合、初期版R02は残るが、Tool結果を含む修正版R02は存在しない場合がある。この場合、Validatorは当該R02を未完了のModel Interactionとして報告し、通常の学習対象には採用しない。

#### R03

R03はInterpretationが生成された時点で初期版を保存する。保存前に取得した中間評価は初期版に含めることができる。保存後に取得した中間評価は、修正版R03を作成して記録する。

### 8.6 正常終了

正常終了時は以下を実施する。

1. Session状態をCompletedにする。
2. 必要なR02/R03を保存する。
3. R00を確定・保存する。
4. R01を確定・保存する。
5. Session全体のValidationを実施する。
6. Validation Reportを生成する。
7. ユーザーが最終評価を行った場合はR04を生成する。

R04は最終評価が行われた場合のみ生成する。

### 8.7 異常終了

予期しない障害によって処理を継続できなくなった場合はAbnormalEndedとする。

- 取得済みの情報を可能な限り保持する。
- 未確定情報を無理に補完しない。
- `interruption_reason`に理由を記録する。
- 可能な範囲でSessionを終了処理する。
- 後からValidationを実施できる状態にする。

### 8.8 意図的中断

ユーザーまたは制御上の判断で処理を中断した場合はInterruptedとする。

- 実行中処理を安全に停止する。
- 取得済み情報を保存する。
- 中断理由を記録する。
- 未完了の処理を正常完了として扱わない。

### 8.9 Recovery

プロセス停止、OS停止、電源断などによってSessionが正常な終了処理を完了できなかった場合、次回起動時にRecoveryを実施する。

RecoveryはRaw Dataとは別の永続化されたSession Stateを利用して、未完了Sessionを検出する。

#### Recovery時のR00の扱い

R00はSession受付時にメモリ上で初期化し、Session終了時にRaw Dataとして保存する。

Session終了前にプロセスが異常終了した場合、メモリ上の未保存R00は失われることを許容する。

- R00の途中経過をRecovery用Session Stateに保存しない。
- Recovery用Session StateからR00を復元してはならない。
- 未保存R00の消失を理由として、Recovery処理を失敗扱いにしてはならない。
- Recoveryでは、既に保存済みのRaw DataとSession Stateに基づいて処理を行う。
- R00が存在しない場合でも、Recoveryのために内容を推測して新規作成してはならない。

R00の未保存データ消失は許容されるデータ損失として扱う。

#### 基本方針

- Recovery用Session StateをRaw Dataとは別に永続化する。
- Raw Dataの通常の確定・保存方針を変更しない。
- R00はSession受付時にメモリ上で初期化し、Session終了時に保存する方針を維持する。
- 既存Raw Dataを通常のRecovery処理で書き換えない。
- 不足する終了情報を補う場合は、Recovery処理として明示的に管理する。
- 正常終了とRecoveryによる終了処理を区別する。
- Recoveryは冪等に実行できること。
- 同一Sessionに対するRecoveryの重複実行を防止する。

#### Recovery Managerの責務

- 未完了Sessionの検出
- Session Stateの読み込み
- Raw Dataの保存状況確認
- R01の存在確認
- 必要な終了情報の確定
- Recovery結果の記録
- Recoveryの重複実行防止
- Recovery中の異常終了への対応

Session Stateに保持する情報、永続化タイミング、Recoveryの詳細な処理順序、Recovery Reportの具体的なSchemaは実装仕様で定義する。

---

## 9. D12：Dataset Builder

### 9.1 責務

Dataset BuilderはRaw Dataから学習目的に応じたTraining RecordおよびTraining Datasetを生成する。

DataCollectorやValidatorは学習価値を判断しない。

| Component | Responsibility |
|---|---|
| DataCollector | Raw Dataの収集・保存 |
| Validator | Raw Dataの品質・整合性検証 |
| Dataset Builder | 学習目的に応じた採用判定・抽出・変換 |

### 9.2 採用判定単位

採用判定は以下の2単位で行う。

- Session単位
- Record単位

Session全体が不採用でも、個別のR02/R03に学習価値があれば採用できる。

個別レコードを抽出する場合も、学習に必要なコンテキストや参照関係を保持する。

#### 修正版レコードの選択

Dataset Builderは、Session単位の判定及び通常のR02/R03処理順序チェーンの走査を行う前に、対象Session内の修正版レコード群を調査し、`correction_of_record_id`による修正関係を解決する。

修正履歴ごとに修正関係をたどり、Latestの修正版を特定する。Latestの特定には修正関係を使用し、`record_created_at`やJSONL上の追記位置を根拠にしてはならない。

R00,R01,R04に修正版がある場合、それぞれのLatest版を、そのSessionで有効なR00,.R01,R04として扱う。

修正レコード自体は通常チェーンの走査対象に含めない。修正版の生成日時やJSONL上の追記位置を、通常チェーンの順序判定に使用してはならない。

修正元とLatestの修正版を同一Datasetに重複採用してはならない。

Latestの修正版がSchema検証、参照整合性検証またはDataset Selection Criteriaを満たさない場合でも、修正元や途中の修正版へ自動的に戻してはならない。その修正履歴に属するレコードは、通常の学習対象から除外し、Selection Reportに理由を記録する。

修正版の採用可否は通常のDataset Selection Criteriaに従って判断する。修正版であることだけを理由に無条件で採用してはならない。

修正版の参照関係に異常がある場合、該当する修正版系列を正常な学習対象として扱ってはならない。

### 9.3 基本採用条件

通常の学習データとして採用するには、以下を満たす必要がある。

- Schema検証に合格している。
- 参照整合性検証に合格している。
- Session Lifecycle検証に合格している。
- Privacy検証に合格している。
- 必要な学習情報が存在する。
- 学習目的に適合する。

検証失敗データを調査・改善目的で利用することは許容する。ただし通常の学習データとは区別する。

### 9.4 Session状態と採用可否

| Session State | 方針 |
|---|---|
| Completed | 採用候補 |
| AbnormalEnded | 原則として個別評価 |
| Interrupted | 原則として個別評価 |
| 状態不明 | 通常の学習データには採用しない |

Session状態だけで一律に採用・不採用を決定しない。

未完了の処理結果を正常完了として扱ってはならない。

### 9.5 R04の評価と採用可否

R04のPass/Failと採用可否を直接結び付けない。

- Pass：成功例として採用候補。
- Fail：失敗例として採用候補。
- 未評価：学習目的に応じて判断。

Failを理由に一律除外しない。失敗例にも学習価値がある。

### 9.6 Learning Modeとの関係

| Learning Mode | 利用できる情報 |
|---|---|
| None | Raw Data収集なし。採用対象なし |
| ResultOnly | 最終成果物・最終評価を中心に判定 |
| All | 中間評価・最終評価の両方を利用可能 |

ResultOnlyで中間評価が存在しないことを不備として扱わない。

Allでも、中間評価スコアが低いことだけを理由に必ず除外するわけではない。

### 9.7 中間評価スコア

中間評価の0〜5スコアについて、固定の採用閾値は設けない。

評価スコアはDataset Builderの抽出条件として利用できるようにする。

学習目的に応じて、高評価データ・低評価データのどちらも利用できる。

### 9.8 採用判定結果の保存

採用判定結果をRaw Dataに追記しない。

Dataset ManifestまたはSelection Reportで管理する。

最低限、以下を記録する。

- 対象Session ID
- 対象Record ID
- 採用・不採用の判定
- 判定理由
- Dataset Selection Criteria Version
- Dataset Builder Version
- 判定日時
- 対象Dataset ID

修正版レコードの選択および修正元との置換処理は、9.2で定義した手順に従う。本節では修正版の選択ロジックを再定義しない。

9.2で定義した手順に従う

### 9.9 Version管理

以下を独立して管理する。

- Logical Schema Version
- Physical Schema Version
- Validator Version
- Evaluation Criteria Version
- Privacy Filter Version
- Dataset Selection Criteria Version
- Dataset Builder Version

### 9.10 再判定

過去のRaw Dataに対する採用判定の再実行を許可する。

- Raw Dataは変更しない。
- 新しいSelection Criteria Versionで再判定する。
- 過去のSelection Reportを保持する。
- 新しいDatasetは別成果物として生成する。
- 過去のDatasetを自動上書きしない。

### 9.11 Dataset出力

Dataset Builderは、採用したRaw Dataから学習目的に応じたTraining Recordを生成する。

出力形式、Dataset ID、Dataset Version、ファイル構成、再生成時の識別方法は、Dataset Builderの詳細設計で定義する。

Raw Dataの保存形式とTraining Datasetの出力形式は別の仕様として扱う。

---

## 10. 必須実装コンポーネント

以下の責務を持つ機能は必ず実装する。責務ごとに独立したクラスやファイルを作成することまでは要求しない。

| No. | Component | Responsibility |
|---|---|---|
| 1 | DataCollector | Record構築・収集・JSONL保存 |
| 2 | JSON Schema | R00〜R04の物理構造定義 |
| 3 | SchemaValidator | JSON Schemaによる構造検証 |
| 4 | ReferenceValidator | ID・参照整合性検証 |
| 5 | LifecycleManager | Session状態・遷移管理 |
| 6 | SemanticValidator | 意味的整合性検証 |
| 7 | DatasetValidator | Dataset全体の検証 |
| 8 | Validation Report Generator | 検証結果の出力 |
| 9 | QuarantineHandler | 不正入力の隔離 |
| 10 | PrivacyFilter | 認証情報・個人情報の検出とマスキング |
| 11 | PrivacyReport | Privacy処理結果の記録 |
| 12 | RecoveryManager | 未完了Sessionの検出・復旧 |
| 13 | DatasetBuilder | 採用判定・抽出・変換 |
| 14 | DatasetSelectionCriteria | 学習目的別の採用条件 |
| 15 | SelectionReport / Dataset Manifest | 採用判定・Dataset構成の記録 |
| 16 | Version Management | 各種Versionの管理 |
| 17 | Test Suite | 正常系・異常系・境界値の自動テスト |

### 10.1 Validatorの必須性

Validatorは必須実装とする。

Schema Validatorだけでなく、Reference、Lifecycle、Semantic、Datasetの各検証を実装する。

### 10.2 DataCollectorの責務

DataCollectorはRaw Dataの構築・収集・保存を担当する。

学習価値の判断、評価結果の自動生成、機密情報の無条件保存を行わない。

### 10.3 Dataset Builderの責務

Dataset BuilderはRaw Dataの品質を検証するValidatorとは別の責務として、学習目的に対する採用判定とデータ変換を行う。

---

## 11. 推奨ディレクトリ構成

以下は責務を分離するための構成案であり、確定したファイル配置ではない。

```text
OllamaToolCallingMvp/
│
├── learning_data/
│   ├── __init__.py
│   │
│   ├── collection/
│   │   ├── data_collector.py
│   │   ├── record_factory.py
│   │   └── id_generator.py
│   │
│   ├── session/
│   │   ├── session_manager.py
│   │   ├── session_state_store.py
│   │   └── recovery_manager.py
│   │
│   ├── validation/
│   │   ├── validator.py
│   │   ├── schema_validator.py
│   │   ├── reference_validator.py
│   │   ├── lifecycle_validator.py
│   │   ├── semantic_validator.py
│   │   ├── dataset_validator.py
│   │   └── quarantine_handler.py
│   │
│   ├── privacy/
│   │   ├── privacy_filter.py
│   │   └── privacy_report.py
│   │
│   ├── evaluation/
│   │   └── evaluation_manager.py
│   │
│   ├── dataset/
│   │   ├── dataset_builder.py
│   │   ├── selection_criteria.py
│   │   └── dataset_manifest.py
│   │
│   ├── schemas/
│   │   └── physical/
│   │       └── v1.0.0/
│   │           └── raw_data.schema.json
│   │
│   └── version_manager.py
│
├── data/
│   ├── raw/
│   ├── quarantine/
│   ├── session_states/
│   ├── validation_reports/
│   ├── privacy_reports/
│   └── datasets/
│
└── tests/
    ├── test_data_collector.py
    ├── test_id_generator.py
    ├── test_schema_validator.py
    ├── test_reference_validator.py
    ├── test_lifecycle_validator.py
    ├── test_privacy_filter.py
    ├── test_session_manager.py
    ├── test_recovery_manager.py
    └── test_dataset_builder.py
```

Raw Data、Session State、Quarantine、Report、Datasetなどの実行時データはGit追跡対象外とする。

---

## 12. 推奨実装順序

依存関係を考慮し、以下の順序で実装する。

1. **Schemaの正式定義**
   - JSON Schema Draft 2020-12
   - R00〜R04
   - 共通項目
   - 必須・NULL制約
   - ID・参照形式
   - Evaluation構造
   - 修正元参照

2. **基本基盤**
   - Schema Manager
   - ID Generator
   - Record Factory
   - Storage Manager

3. **DataCollectorの拡張**
   - Session単位のJSONL保存
   - 1レコード1回の追記
   - 書き込みエラー処理
   - ID重複検査

4. **Validator**
   - Schema Validator
   - Reference Validator
   - Lifecycle Validator
   - Semantic Validator
   - Dataset Validator
   - Validation Report
   - Quarantine

5. **PrivacyFilter**
   - 認証情報検出
   - 個人情報検出
   - マスキング・除去
   - Privacy Report
   - Git追跡除外

6. **Evaluation Manager**
   - 中間評価
   - 最終評価
   - 評価主体の制限
   - 評価基準Version管理

7. **SessionManager・Recovery**
   - Lifecycle状態管理
   - R00〜R04の生成制御
   - Session State永続化
   - 異常終了検出
   - Recovery
   - Recovery重複防止

8. **Dataset Builder**
   - Selection Criteria
   - 採用判定
   - 抽出・変換
   - Manifest / Selection Report
   - 再判定・再生成

9. **統合テスト**
   - 正常Session
   - 異常終了Session
   - 中断Session
   - Recovery
   - ID重複
   - 参照破損
   - 不正JSON
   - 機密情報検出
   - 修正元参照
   - Dataset再生成
   - Version変更

---

## 13. 詳細設計で確定する事項

本書で基本方針は確定しているが、実装前または実装中に詳細化が必要な事項を以下に示す。

| 項目 | 詳細化する内容 |
|---|---|
| R00〜R04内部構造 | object内部の全フィールド、型、制約 |
| Evaluation内部構造 | 複数評価オブジェクト、評価項目、評価対象外の表現 |
| 修正レコード | `correction_of_record_id`のJSON Schema制約、参照検証 |
| JSON Schema | `additionalProperties`、条件分岐、レコード種別識別 |
| Validator | Critical / Error / Warningの具体的判定基準 |
| Quarantine | 保存形式、保存失敗時の処理 |
| Privacy Filter | 検出ルール、誤検出・検出漏れの扱い |
| Recovery | Session Stateの具体的な項目、永続化タイミング、復旧順序 |
| 複数プロセス制御 | ID発行・Recovery・JSONL書き込みの排他方式 |
| JSONL耐久性 | flush、fsync等の永続化保証 |
| Dataset Builder | 学習方式別の変換規則・出力形式 |
| Dataset Version | Dataset ID、Version、再生成・保存規則 |
| 日付ディレクトリ | Session受付日を確定するタイムゾーン |

これらは今回の合意を覆すものではなく、実装可能な詳細仕様に落とし込むための残作業である。

---

## 14. 実装完了の判定基準

| No. | 完了条件 |
|---|---|
| 1 | JSON Schemaが正式に定義されている |
| 2 | R00〜R04の生成処理が実装されている |
| 3 | UUID v7発行と全Dataset横断の一意性検査が実装されている |
| 4 | Session単位のJSONL保存が実装されている |
| 5 | Raw Dataの不変性と機密情報削除例外が実装されている |
| 6 | Raw Dataおよび実行時データがGit追跡対象外である |
| 7 | ValidatorのL1〜L3検証が実装されている |
| 8 | Validation Reportが生成される |
| 9 | Quarantineが実装されている |
| 10 | PrivacyFilterが実装されている |
| 11 | Privacy Reportが生成される |
| 12 | Session Lifecycle管理が実装されている |
| 13 | Recovery用Session Stateが永続化される |
| 14 | 異常終了後のRecoveryが実装されている |
| 15 | Evaluation Managerが実装されている |
| 16 | 評価主体がUser / Administratorに制限されている |
| 17 | Dataset Builderが実装されている |
| 18 | Selection Report / Dataset Manifestが生成される |
| 19 | Version管理が実装されている |
| 20 | 正常系・異常系・境界値の自動テストが通る |
| 21 | Schemaと実装の整合性が確認されている |

Learning Data収集システムが単独で動作し、上記の実装とテストが完了するまでは、実際のOCAプロンプト実行やOllamaを利用した学習データ収集を再開しない。

それまでは固定データおよびMockを利用した実装・テストに限定する。

---

## 15. 文書管理

本書はD01〜D12の合意内容および実装要件を統合した設計文書である。

個々のフィールドの物理構造・型・必須条件・制約は、`OCA-Learning-Data-Schema.md`およびJSON Schemaを正規の定義とする。

本書とSchemaに矛盾が発生した場合は、D01〜D12で合意した設計決定を基準としてSchemaを改訂する。ただし、物理Schemaの具体的な制約は、合意内容を満たす形でJSON Schemaに定義する。

実装時に問題が発見された場合は、推測で仕様を変更せず、問題と影響範囲を確認したうえで必要な設計変更を行う。

# 追記

Validatorとテストへの反映事項
今回の変更は文書だけで終わらせず、実装時に以下の検証・処理を追加する必要があります。
対象	必要な検証・処理
Schema Validator	R00〜R04の修正版構造を許容する
Reference Validator	修正元の存在、同一Session、同種レコード、自己参照・循環参照を検証する
Reference Validator	修正元1件に対して直接の修正版が複数存在しないことを検証する
Semantic Validator	修正履歴が線形構造であることを検証する
Dataset Builder	通常チェーン走査前に修正関係を解決し、Latestを特定する
Dataset Builder	通常チェーン上の修正元を有効修正版に置換する
Dataset Validator	修正元と有効修正版が同一Datasetに重複採用されていないことを検証する
Test Suite	R00〜R04それぞれの修正をテストする
Test Suite	多段修正、分岐、循環参照、Latest特定、通常チェーン置換をテストする
特に、以下のケースは必須テストです。

```text
通常チェーン:
A → B → C → D

修正履歴:
B → B'
C → C'

Dataset Builderの出力:
A → B' → C' → D
```

ここで、B'とC'はそれぞれ通常チェーン上のBとCの有効修正版です。

修正版自体は通常チェーンに参加せず、通常チェーン上の修正元を置換する形で出力されます。

また、修正版が通常のSelection Criteriaを満たさない場合、無条件に採用するわけではありません。