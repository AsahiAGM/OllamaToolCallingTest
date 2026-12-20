D12-01〜10について、すべて合意済みとして確定します。

これでD01〜D12の設計検討は完了です。以下に、まずD12の確定内容を整理し、その後にD00〜D12の合意事項と、実装時に必ず必要となる追加要件をまとめます。

なお、**D00については、独立した検討項目としての明示的な合意内容を確認できませんでした。** そのため、D00の内容を推測で補完せず、D01〜D12を横断する基本方針と区別して記載します。

ID

設計項目

内容

D01

共通項目

全レコードに共通する項目と責務

D02

項目の型

各項目のデータ型

D03

必須・任意

必須項目、任意項目、NULL許容条件

D04

ID仕様

record_id、session_id、参照IDの形式と一意性

D05

時系列・順序

R02 / R03の共通時系列リンク

D06

Schema定義形式

Schemaの機械可読な定義形式

D07

JSONL保存構造

Raw Dataのファイル・レコード保存形式

D08

Evaluation構造

中間評価と最終評価の構造

D09

データ検証

Raw Dataの整合性・妥当性検証

D10

プライバシー

保存禁止情報、マスキング、削除方針

D11

Session Lifecycle

Learning Mode、Git Baseline、Commit、復元処理

D12

学習データ採用条件

Learning Mode別の収集対象とDataset採用条件

# **1. D12：学習データ採用条件の合意事項**

D12 全面合意・確定

## **1.1 採用判定の単位**

採用判定は以下の2単位で行う。

- Session単位：Session全体の採用可否。
- Record単位：個別のRaw Dataレコードの採用可否。

Session全体が不採用でも、個別のR02・R03に学習価値があれば採用できる。

ただし、個別レコードを抽出する場合も、学習に必要なコンテキストや参照関係を保持する。

## **1.2 採用判定の責務**

採用判定はDataset Builderの責務とする。

| コンポーネント         | 責務                 |
| --------------- | ------------------ |
| DataCollector   | Raw Dataの収集・保存     |
| Validator       | Raw Dataの品質・整合性検証  |
| Dataset Builder | 学習目的に応じた採用判定・抽出・変換 |

DataCollectorとValidatorは学習価値を判断しない。

## **1.3 採用条件**

通常の学習データとして採用するには、以下を満たす必要がある。

- Schema検証に合格している。
- 参照整合性検証に合格している。
- Session Lifecycle検証に合格している。
- Privacy検証に合格している。
- 必要な学習情報が存在する。
- 学習目的に適合する。

検証に失敗したデータを調査・改善目的で利用することまでは禁止しない。ただし、通常の学習データとは区別する。

## **1.4 Session終了状態と採用可否**

| Session状態     | 採用方針            |
| ------------- | --------------- |
| Completed     | 採用候補            |
| AbnormalEnded | 原則として個別評価       |
| Interrupted   | 原則として個別評価       |
| 状態不明          | 通常の学習データには採用しない |

終了状態だけで一律に採用・不採用を決定しない。

未完了の処理結果を正常な完了結果として扱ってはならない。

## **1.5 最終評価と採用可否**

R04のPass / Failと採用可否は直接結び付けない。

- Pass：成功例として採用候補。
- Fail：失敗例として採用候補。
- 未評価：学習目的に応じて判断。

失敗例にも学習価値があるため、Failを理由に一律除外しない。

## **1.6 Learning Modeとの関係**

| Learning Mode | 利用できる情報             |
| ------------- | ------------------- |
| None          | Raw Data収集なし。採用対象なし |
| ResultOnly    | 最終成果物・最終評価を中心に判定    |
| All           | 中間評価・最終評価の両方を利用可能   |

ResultOnlyで中間評価が存在しないことを不備として扱わない。

Allでも、中間評価が低いことだけを理由に必ず除外するわけではない。

## **1.7 中間評価スコア**

D08で定義した0〜5の評価スコアについて、固定の採用閾値は設けない。

評価スコアはDataset Builderの抽出条件として利用できるようにする。

学習目的に応じて、高評価データ・低評価データのどちらも利用できる。

## **1.8 採用判定結果の保存**

Raw Dataは不変とするため、採用判定結果をRaw Dataに追記しない。

Dataset ManifestまたはSelection Reportで管理する。

記録項目：

- 対象Session ID
- 対象Record ID
- 採用・不採用の判定
- 判定理由
- 採用条件Version
- Dataset Builder Version
- 判定日時
- 対象Dataset ID

## **1.9 Version管理**

以下を独立して管理する。

- Logical Schema Version
- Physical Schema Version
- Validator Version
- Evaluation Criteria Version
- Privacy Filter Version
- Dataset Selection Criteria Version
- Dataset Builder Version

## **1.10 再判定**

過去のRaw Dataに対する採用判定の再実行を許可する。

- Raw Dataは変更しない。
- 新しい採用条件Versionで再判定する。
- 過去のSelection Reportは保持する。
- 新しいDatasetは別成果物として生成する。
- 過去のDatasetを自動上書きしない。

## **1.11 D12の必須実装要件**

- Dataset Builder
- Session単位・Record単位の採用判定
- Dataset Selection Criteria
- Dataset Manifest / Selection Report
- 採用条件のVersion管理
- 採用判定の再実行
- Dataset生成結果のVersion管理・保存
- Dataset Builderの自動テスト

# **2. D00〜D12：全合意事項**

## **D00：全体方針**

D00について独立した合意事項は確認できていません。

ただし、D01〜D12を通じて確定した横断的な基本方針は以下です。

1. Raw Dataは学習方式に依存しない。
2. Raw Dataは収集した情報の意味と構造を保持する。
3. Dataset Builderが学習目的に応じて抽出・変換する。
4. Raw DataはJSONL形式で保存し、1レコードを1行とする。
5. Raw Dataは原則として生成後変更不可。
6. データ構造・参照関係・評価情報を明確に定義する。
7. データ品質検証と学習データ採用判定を分離する。
8. Schemaや各種処理のVersionを管理する。
9. ローカル環境での動作を基本とする。
10. 実装・テストで問題が見つかった場合は、Schema側も改善する。

## **D01：共通項目**

合意済み

全レコードR00〜R04に以下の共通項目を保持する。

| フィールド                     | 内容                      |
| ------------------------- | ----------------------- |
| `record_id`               | レコード固有ID                |
| `session_id`              | Session ID              |
| `logical_schema_version`  | Logical Schema Version  |
| `physical_schema_version` | Physical Schema Version |
| `oca_version`             | OCA Version             |
| `collector_version`       | DataCollector Version   |
| `environment`             | 実行環境情報                  |

共通項目はR00だけでなく、R01〜R04にも保持する。

Schema 1.7の既存記述にはR00のみが共通メタデータを保持する旨の記載があるため、後で文書を改訂して矛盾を解消する。

共通項目は共通定義とレコード固有項目を分離して管理する。

## **D02：項目の型**

合意済み

Raw Dataは学習方式に依存しない。

JSON型の基本方針：

| データ性質                  | JSON型           |
| ---------------------- | --------------- |
| ID・Version・Status・Mode | string          |
| 日時                     | string          |
| 自由記述                   | string          |
| 構造化単一データ               | object          |
| 複数構造化データ               | array of object |
| 整数                     | integer         |
| 小数                     | number          |
| 真偽値                    | boolean         |

日時はISO 8601形式。

### **R00〜R04の項目**

**R00：Session Context**

- `created_at`
- `learning_mode`
- `initial_request`
- `pre_session_interactions`
- `confirmed_prompt`

**R01：Session**

- `status`
- `started_at`
- `completed_at`
- `interruption_reason`
- `baseline_commit_sha`
- `final_commit_sha`

**R02：Model Interaction**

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

モデルによるフィールド差異を許容する。

**R03：Interpretation**

- `previous_record_id`
- `source_response_record_id`
- `requirements`
- `constraints`
- `tasks`
- `assumptions`
- `ambiguities`
- `created_at`
- `intermediate_evaluation`

**R04：Evaluation**

- `result`
- `evaluation_criteria_version`
- `evaluated_at`
- `comments`

## **D03：必須・任意・NULL許容**

合意済み

基本方針：

1. Schemaで定義された項目は原則すべて必須。
2. 値がない場合も項目自体を省略しない。
3. NULLが許容される項目は`null`で表現する。
4. 配列型はNULL不可。要素なしは`[]`。
5. 項目省略は原則Schema違反。

| 表現     | 意味                |
| ------ | ----------------- |
| `[]`   | 確認した結果、該当要素なし     |
| `null` | 未確定・未評価・条件上設定できない |
| 項目省略   | 原則不可              |

### **共通項目**

すべて必須・NULL不可。

### **R00**

| 項目                         | NULL |
| -------------------------- | ---- |
| `created_at`               | 不可   |
| `learning_mode`            | 不可   |
| `initial_request`          | 不可   |
| `pre_session_interactions` | 不可   |
| `confirmed_prompt`         | 可    |

### **R01**

以下はすべて必須だが、NULLを許容する。

- `status`
- `started_at`
- `completed_at`
- `interruption_reason`
- `baseline_commit_sha`
- `final_commit_sha`

### **R02**

- `previous_record_id`：NULL可
- `created_at`：NULL不可
- `request_messages`：NULL不可
- `tool_definitions`：NULL不可
- `response`：NULL不可
- `tool_results`：NULL不可
- `tool_errors`：NULL不可
- `intermediate_evaluation`：NULL可

### **R03**

- `previous_record_id`：NULL可
- `source_response_record_id`：NULL可
- `requirements`：NULL不可
- `constraints`：NULL不可
- `tasks`：NULL不可
- `assumptions`：NULL不可
- `ambiguities`：NULL不可
- `created_at`：NULL不可
- `intermediate_evaluation`：NULL可

### **R04**

- `result`：NULL不可
- `evaluation_criteria_version`：NULL不可
- `evaluated_at`：NULL不可
- `comments`：NULL可

## **D04：ID仕様**

合意済み

### **Session ID**

UUID v7を採用する。

### **Record ID**

Prefix + UUID v7。

```
R00_<UUIDv7>
R01_<UUIDv7>
R02_<UUIDv7>
R03_<UUIDv7>
R04_<UUIDv7>
```

Prefixはレコード種別、UUID部分は固有識別子を示す。

### **一意性**

- `session_id`：全データセットを通じて一意。
- `record_id`：全データセットを通じて一意。

### **ID発行処理**

1. UUID v7を生成。
2. 既存データセット内で重複確認。
3. 重複がなければ採用。
4. 重複があれば再発行。

複数プロセスによる同時発行時には、検査と登録の競合を防ぐ必要がある。

### **参照ID**

`previous_record_id`：

- R02またはR03のRecord ID。
- Session内の最初のR02/R03はNULL。
- 参照先は実在すること。
- 参照先は同一Sessionであること。
- 参照先は自身より前のレコードであること。

`source_response_record_id`：

- R02のRecord IDのみ。
- 対応するR02がない場合はNULL。
- 参照先は実在し、同一Sessionであること。

参照整合性は、存在・型・Session・時系列の4点で検証する。

## **D05：時系列・順序**

合意済み

R02/R03の正規の順序情報には`previous_record_id`を使用する。

- 連番Sequenceは追加しない。
- Linked Listの概念でレコードを関連付ける。
- UUID v7や`created_at`は厳密な順序保証に使用しない。
- `created_at`はレコード生成日時を表す。
- 同一時刻の複数レコードを許容する。
- 時刻の逆転・ズレを許容する。
- 時刻の矛盾はデータ品質上の異常として検出するが、Criticalにはしない。

Session内では、

1. 最初のR02/R03は`previous_record_id = null`。
2. 2件目以降は直前のR02/R03を参照。
3. 各レコードは直前のレコードを1つだけ参照。
4. 循環参照は禁止。
5. 複数の順序チェーンは禁止。
6. 最後のレコードから逆方向にたどることで全体の順序を復元可能にする。

## **D06：Schema定義形式**

合意済み

### **Markdown + JSON Schema**

両方を使用する。

- JSON Schema：物理構造の正規定義。
- Markdown：論理的な意味、設計意図、制約、運用ルールの説明。

JSON Schemaを先に定義し、その内容をMarkdownで説明する。

### **JSON Schema仕様**

公式公開仕様の2020-12を採用する。

```
{
  "$schema": "https://json-schema.org/draft/2020-12/schema"
}
```

### **ファイル配置**

```
OllamaToolCallingMvp/
└── learning_data/
    └── schemas/
        └── physical/
            └── v1.0.0/
                └── raw_data.schema.json
```

### **ファイル構成**

R00〜R04を単一JSON Schemaファイルで管理する。

- `$defs`に各レコード定義を置く。
- 共通項目も共通定義として管理する。
- 最上位の`oneOf`でR00〜R04のいずれかに適合することを検証する。

### **Version管理**

Physical SchemaにはSemantic Versioningを採用する。

| 変更                   | Version |
| -------------------- | ------- |
| 互換性を破る構造変更           | MAJOR   |
| 既存データを受け入れたまま許容範囲を拡張 | MINOR   |
| 検証対象の許容範囲に影響しない修正    | PATCH   |

MarkdownからJSON Schemaを自動生成しない。

JSON Schemaを正規定義として管理し、Markdownと矛盾しないことを検証する。

## **D07：JSONL保存構造**

合意済み

### **保存単位**

Sessionごとに1つのJSONLファイルを作成する。

### **ディレクトリ構造**

```
data/
└── raw/
    └── YYYY/
        └── MM/
            └── DD/
                └── <session_id>.jsonl
```

- 年・月・日でディレクトリ分割。
- ファイル名はSession ID。
- 日付はSession受付日を基準とする。
- Session終了時に日付ディレクトリを変更しない。

### **保存順序**

生成順に追記する。

論理的な順序はD05の`previous_record_id`を正とする。行番号を正規の順序情報として扱わない。

### **Raw Dataの不変性**

Raw Dataは原則として生成後変更不可。

明らかな障害・問題・論理矛盾が発見された場合に限り、修正を認める。

その際も、

- 元レコードは残す。
- 修正後の新しいRaw Dataを作成する。
- 元レコードと修正後レコードの関係を追跡可能にする。

### **書き込み方式**

レコードはメモリ上で構築する。

情報を取得するたびにメモリ上のレコードを更新し、確定した時点でJSONLへ1回だけ追記する。

既存行を書き換える方式は採用しない。

書き込み失敗時は呼び出し元に通知し、不完全な末尾レコードを検出できるようにする。自動削除・修復はしない。

## **D08：Evaluation構造**

合意済み

### **中間評価**

R02・R03それぞれに`intermediate_evaluation`を保持する。

評価主体はUserとOCAの両方を許容し、主体を区別する。

### **評価項目**

R02：

- `correctness`
- `completeness`
- `instruction_compliance`
- `consistency`
- `tool_selection`
- `tool_execution`

R03：

- `correctness`
- `completeness`
- `instruction_compliance`
- `consistency`

### **評価尺度**

0〜5の整数。

| スコア | 意味                    |
| --- | --------------------- |
| 0   | 評価対象として成立していない、完全に不適切 |
| 1   | 重大な問題がある              |
| 2   | 複数の重要な問題がある           |
| 3   | 一部問題はあるが概ね成立          |
| 4   | 軽微な問題のみ               |
| 5   | 要求を十分に満たす             |

各評価項目はスコアとコメントを持つ。

未評価の項目はNULLとし、評価対象外かどうかは評価基準Versionと対象種別から判断する。

### **中間評価のメタデータ**

- `evaluator`
- `evaluated_at`
- `evaluation_criteria_version`
- `scores`
- `comments`

### **最終評価（R04）**

ユーザーによるSession全体の最終成果物評価。

- `result`：Pass / Fail
- `evaluation_criteria_version`
- `evaluated_at`
- `comments`

### **中間評価と最終評価**

独立して保存する。

中間評価から最終評価を自動算出しない。

中間評価が高評価でも最終評価がFailになることはあり、逆もあり得る。

## **D09：データ検証**

合意済み

### **検証レベル**

| レベル | 対象        | 内容                       |
| --- | --------- | ------------------------ |
| L1  | レコード      | JSON構文・型・必須項目・値制約        |
| L2  | Session   | ID参照・Session一致・重複・順序チェーン |
| L3  | Session全体 | Lifecycle・生成条件・意味整合性     |

L1はJSON Schema、L2・L3はPython側のValidatorが担当する。

### **検証タイミング**

1. 保存直前：L1。
2. Session終了時：L2・L3。
3. Dataset Builder読み込み時：L1・L2・L3。

異常終了Sessionも後から検証できるようにする。

### **検証失敗時**

| 分類       | 例                      | 対応            |
| -------- | ---------------------- | ------------- |
| Critical | JSON構文不正、ID重複、必須項目欠落   | 保存拒否または隔離     |
| Error    | 参照先不存在、Session不一致、順序破損 | 正常データとして採用しない |
| Warning  | 時刻の逆転、軽微な不整合           | 保存許可・警告記録     |

検証失敗による既存Raw Dataの自動修正・削除は禁止。

### **Validation Report**

Raw Dataとは別に保存する。

- Session ID
- 検証日時
- Validator Version
- 対象Schema Version
- 検証結果
- 検出した問題

### **Version管理**

Validator Versionを独立管理する。

### **未完了Session**

Session状態に応じて検証条件を切り替える。

未完了であること自体はSchema違反としない。

### **検証範囲**

- レコード単位
- Session単位
- データセット単位

全データセットを通じたID重複も検証する。

### **Quarantine**

構造検証に失敗した入力は正常なRaw Dataに混入させず、隔離領域に保存する。

```
data/
├── raw/
├── quarantine/
└── validation_reports/
```

### **学習採用判定との分離**

D09はデータ品質を判定し、D12は学習価値を判定する。

### **必須実装要件：Validator**

**Validatorは必須実装コンポーネントである。**

最低限、以下の責務を実装する。

| 実装対象                | 責務                 |
| ------------------- | ------------------ |
| Schema Validator    | JSON Schemaによる構造検証 |
| Reference Validator | ID・参照整合性検証         |
| Lifecycle Validator | Session状態・生成条件の検証  |
| Semantic Validator  | 意味的整合性検証           |
| Dataset Validator   | 全データセットの検証         |
| Validation Report   | 検証結果出力             |
| Quarantine Handler  | 不正入力の隔離            |
| Test Suite          | 正常系・異常系・境界値テスト     |

8つの独立クラスにする必要はないが、責務は分離する。

## **D10：プライバシー・機密情報**

合意済み

### **収集原則**

学習・評価に必要な情報のみ収集する。

LLMに渡された情報であっても、機密情報なら無条件に保存しない。

### **認証情報**

以下は保存禁止。

- パスワード
- API Key
- Access Token / Refresh Token
- 秘密鍵
- セッションCookie
- 認証情報を含む接続文字列
- その他のアクセス情報

保存前にマスキングまたは除去する。

### **個人情報**

原則として除外する。

学習目的上必要な場合のみ、必要最小限を保存する。

### **マスキング**

Raw Data保存前に実施する。

マスキング実施の事実・対象フィールドなどはPrivacy Reportで管理する。秘密情報そのものは記録しない。

### **環境情報**

保存可能：

- OS種類・Version
- Python Version
- OCA Version
- モデル識別情報
- GPU種類など必要なハードウェア情報

原則保存しない：

- OSユーザー名
- ホームディレクトリ絶対パス
- IPアドレス
- MACアドレス
- デバイス固有ID
- 不要な環境変数値

### **アクセス制御**

- ローカル保存を基本とする。
- Gitへのコミット対象から除外する。
- 外部サービスへの自動アップロードは禁止。
- 必要なプログラムのみが読み取る構成にする。

`.gitignore`だけでなく、Gitの追跡状態も確認する。

### **保存期間**

一律の保存期限は設定しない。

ユーザーの明示的な操作による削除を許可する。

Dataset BuilderによるRaw Dataの自動削除は禁止。

### **必須実装要件：Privacy Filter**

- `PrivacyFilter`
- 認証情報検出ルール
- 個人情報検出ルール
- `PrivacyReport`
- Git追跡除外設定
- Privacy Filterの自動テスト

検出漏れがあり得るため、完全な情報漏洩防止機構とは扱わない。

## **D11：Session Lifecycle**

合意済み

### **Session状態**

| 状態            | 意味              |
| ------------- | --------------- |
| Pending       | Session受付済み・開始前 |
| Running       | 実行中             |
| Completed     | 正常終了            |
| AbnormalEnded | 予期しない障害による終了    |
| Interrupted   | 意図的な中断          |

終端状態はCompleted・AbnormalEnded・Interrupted。

### **Session開始**

- Session ID発行。
- R00構築・確定・保存。
- R01の情報を構築。
- SessionをRunningにする。

### **R02**

Model Interactionごとに1レコードを生成する。

モデル入力・Tool定義・Assistant Response・Tool Result・Tool Errorを記録する。

### **R03**

Interpretationごとに生成する。

`source_response_record_id`で対象R02を参照する。

### **正常終了**

- 必要なR02/R03を保存。
- SessionをCompletedにする。
- R01の終了情報を確定・保存。
- Session全体をValidationする。
- Validation Reportを生成する。

R04はユーザー最終評価時のみ生成する。

### **異常終了**

- AbnormalEndedとして扱う。
- 取得済み情報を可能な限り保持する。
- 未確定情報を無理に補完しない。
- `interruption_reason`を記録する。
- 後からValidationを実施する。

### **意図的中断**

- Interruptedとして扱う。
- 実行中処理を安全に停止する。
- 取得済み情報を保存する。
- 中断理由を記録する。

### **Recovery**

プロセス停止などで未完了Sessionが残った場合、次回起動時に検出・復旧する。

- 既存Raw Dataは変更しない。
- 不足している情報を確認する。
- 必要な補正情報を新規レコードとして記録する。
- 正常終了とRecovery成功を区別する。

### **R01保存タイミング**

R01はSession終了時に最終状態を確定して保存する。

R00はSession受付時に保存する。

プロセスが突然停止した場合、次回起動時のRecoveryでR01を生成する。

### **Recovery重複防止**

- 対象Sessionを特定する。
- R01の存在確認。
- 存在する場合は再生成しない。
- 存在しない場合のみ復旧。
- Recovery結果を記録。
- 複数プロセスによる同時Recoveryを防止。

### **必須実装要件**

- Session Lifecycle管理機構
- 状態遷移
- R00〜R04生成・確定処理
- 異常終了検出
- Recovery
- Recovery重複実行防止
- Session Lifecycle Validator
- Lifecycle自動テスト

## **D12：学習データ採用条件**

上記「1. D12：学習データ採用条件の合意事項」を正規の確定内容とする。

# **3. 実装必須コンポーネント一覧**

ここが今回の総まとめで最も重要な部分です。

設計合意だけで実装が進むわけではありません。各責務を持つプログラムを実際に作成し、相互に連携させる必要があります。

以下を実装対象として固定します。

## **3.1 コアコンポーネント**

**DataCollector**

既存・拡張必須

Raw Dataの生成・収集・JSONL保存。

必須機能：

- レコード構築
- ID発行
- 重複検査
- JSONシリアライズ
- Session単位のJSONL追記
- 書き込み失敗通知
- 保存先管理

  **Schema Manager**

  新規実装

  Schemaの読み込みとVersion管理。

必須機能：

- JSON Schema読み込み
- Physical Schema Versionの管理
- 適用Schemaの選択
- Schema互換性の管理

  **Validator**

  必須新規実装

  Raw Dataの品質検証。

必須機能：

- Schema Validator
- Reference Validator
- Lifecycle Validator
- Semantic Validator
- Dataset Validator
- Validation Report生成
- Quarantine処理

  **PrivacyFilter**

  必須新規実装

  Raw Data保存前の機密情報対策。

必須機能：

- 認証情報検出
- 個人情報検出
- マスキング・除去
- Privacy Report生成

  **SessionManager**

  必須新規実装

  SessionのLifecycle管理。

必須機能：

- Session開始・終了
- 状態遷移
- R00〜R04生成タイミング管理
- 異常終了処理
- 中断処理
- Recovery

  **DatasetBuilder**

  必須新規実装

  Raw DataからTraining Datasetを構築。

必須機能：

- Raw Data読み込み
- 採用条件適用
- Session / Record単位の選別
- データ抽出・変換
- Dataset Manifest生成
- Selection Report生成
- 再判定・再生成

## **3.2 補助コンポーネント**

| コンポーネント            | 役割                                        |
| ------------------ | ----------------------------------------- |
| ID Generator       | UUID v7発行・重複確認                            |
| Record Factory     | R00〜R04の構築                                |
| Evaluation Manager | 中間評価・最終評価の構築と管理                           |
| Recovery Manager   | 異常終了Sessionの復旧                            |
| Report Manager     | Validation / Privacy / Selection Report管理 |
| Version Manager    | Schema・Validator・Criteria等のVersion管理      |
| Storage Manager    | JSONL・Report・Datasetの保存管理                 |

これらをすべて独立したクラスにする必要はありません。実装規模に応じて統合できますが、責務は明確に分離します。

# **4. ディレクトリ構成案**

現在の`learning_data/data_collector.py`を出発点として、最終的には次の構成を推奨します。

```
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

これは確定したファイル構成ではなく、合意済み責務を実装するための構成案です。

特に、現在の`learning_data/data_collector.py`を必ずこの通りに分割するという意味ではありません。実装時に依存関係を確認して決定します。

# **5. 推奨実装順序**

依存関係を考慮すると、次の順序が合理的です。

1. **Schemaの正式定義**
   - JSON Schema Draft 2020-12
   - R00〜R04
   - 共通項目
   - 必須・NULL制約
   - ID・参照形式
   - Evaluation構造

   D01〜D08の合意内容を機械検証可能な形式にする。
2. **基本基盤の実装**
   - Schema Manager
   - ID Generator
   - Record Factory
   - Storage Manager

   Raw Dataを正しい形式で生成・保存できるようにする。
3. **DataCollectorの拡張**
   - Session単位のJSONL保存
   - 1レコード1回の追記
   - 書き込みエラー処理
   - ID重複検査

   現在のDataCollectorを実用的な収集機構に発展させる。
4. **Validatorの実装**
   - Schema Validator
   - Reference Validator
   - Semantic Validator
   - Dataset Validator
   - Validation Report
   - Quarantine

   ここは独立した実装工程として必須。
5. **PrivacyFilterの実装**
   - 機密情報検出
   - マスキング
   - Privacy Report
   - Git追跡除外

   保存前のデータ保護を実現する。
6. **Evaluation Managerの実装**
   - 中間評価
   - 最終評価
   - 評価基準Version管理
   - 評価データの構築

   D08の評価構造を実装する。
7. **SessionManager・Recoveryの実装**
   - Lifecycle状態管理
   - R00〜R04の生成制御
   - 異常終了検出
   - Recovery
   - Recovery重複防止

   D11のSession管理を完成させる。
8. **Dataset Builderの実装**
   - 採用条件
   - 採用判定
   - 抽出・変換
   - Manifest / Selection Report
   - 再判定

   D12の学習データ構築を実現する。
9. **統合テスト・仕様整合性確認**
   - 正常Session
   - 異常終了Session
   - 中断Session
   - ID重複
   - 参照破損
   - 不正JSON
   - 機密情報検出
   - Dataset再生成
   - Version変更

   全コンポーネントを統合して検証する。

# **6. 実装時に特に注意すべき未確定・要詳細化事項**

ここは、合意済み事項と混同しないよう明確にしておきます。

今回のD01〜D12で基本方針は確定しましたが、すべてのフィールドや処理アルゴリズムが決まったわけではありません。

実装前または実装中に詳細化する必要がある事項があります。

| 項目              | 詳細化が必要な内容                                         |
| --------------- | ------------------------------------------------- |
| R00〜R04の内部構造    | object内部の全フィールド、型、制約                              |
| 修正レコード          | 元レコードID・修正理由・修正関係の表現                              |
| 中間評価            | UserとOCAの評価を1つの`intermediate_evaluation`内でどう表現するか |
| 評価対象外           | 未評価と評価対象外の識別方法                                    |
| JSON Schema     | `additionalProperties`の扱い、条件分岐、各レコードの識別方法         |
| Validator       | Critical / Error / Warningの具体的判定基準                |
| Quarantine      | 不正入力の保存形式・保存失敗時の処理                                |
| Privacy Filter  | 検出ルール、マスキング対象、誤検出時の扱い                             |
| R01 Recovery    | R00・R02等から未完了Sessionを検出する具体的方法                    |
| 複数プロセス制御        | ID発行・Recovery・JSONL書き込みの排他方式                      |
| Dataset Builder | 学習方式別の変換規則・出力形式                                   |
| Dataset Version | Datasetの識別子・再生成・保存規則                              |

これらは今回の合意を覆すものではありません。実装可能な詳細仕様に落とし込むための残作業です。

特に、以下の3点は実装時に注意が必要です。

**① 修正レコードとR00〜R04の関係**

D07では修正版を新しいRaw Dataとして作成すると合意しましたが、修正版を既存のR00〜R04のどの種類として表現するか、あるいは補正専用のレコード種別を追加するかは未確定です。

**② 中間評価の複数評価主体**

D08ではUserとOCAの両方を評価主体として認めましたが、現行の`intermediate_evaluation`が単一の評価オブジェクトである場合、複数主体の評価をどのように格納するかを物理Schemaで確定する必要があります。

**③ R01のRecovery**

R01はSession終了時に確定するため、異常終了時にはR01が存在しない状態が発生します。

そのため、R00や保存済みR02/R03から未完了Sessionを検出する方法、Recoveryの排他制御、復旧処理の冪等性を具体化する必要があります。

# **7. 実装完了の判定基準**

最後に、Learning Data収集システムを完成と判断する条件を整理します。

単にDataCollectorがJSONLを書けるだけでは完成ではありません。

| No. | 完了条件                                      |
| --- | ----------------------------------------- |
| 1   | JSON Schemaが正式に定義されている                    |
| 2   | R00〜R04の生成処理が実装されている                      |
| 3   | UUID v7発行と一意性検査が実装されている                   |
| 4   | Session単位のJSONL保存が実装されている                 |
| 5   | Raw Dataの不変性が保証されている                      |
| 6   | Validatorが実装され、3段階の検証ができる                 |
| 7   | Validation Reportが生成される                   |
| 8   | Quarantineが実装されている                        |
| 9   | PrivacyFilterが実装されている                     |
| 10  | Privacy Reportが生成される                      |
| 11  | Session Lifecycle管理が実装されている               |
| 12  | 異常終了後のRecoveryが実装されている                    |
| 13  | Evaluation Managerが実装されている                |
| 14  | Dataset Builderが実装されている                   |
| 15  | Selection Report / Dataset Manifestが生成される |
| 16  | Version管理が実装されている                         |
| 17  | 正常系・異常系の自動テストが通る                          |
| 18  | Schemaと実装の整合性が確認されている                     |

**開発再開条件**

上記の実装とテストが完了し、Learning Data収集システムが単独で動作することを確認してから、OCAを使った実際の開発・プロンプト実行を再開する。

それまでは固定データ・Mockを利用した実装とテストに限定する。

# **8. 最終整理**

今回のD01〜D12によって、OCA Learning Dataの基本設計は以下のように定まりました。

```
                   OCA
                    |
                    v
              SessionManager
                    |
          +---------+---------+
          |                   |
          v                   v
      R00 / R01          R02 / R03
          |                   |
          +---------+---------+
                    |
                    v
              DataCollector
                    |
                    v
               PrivacyFilter
                    |
                    v
                 Validator
                    |
                    v
                Raw Data
                 (JSONL)
                    |
          +---------+---------+
          |                   |
          v                   v
     Validation          Recovery
       Report              |
          |                |
          +---------+------+
                    |
                    v
              Dataset Builder
                    |
          +---------+---------+
          |                   |
          v                   v
      採用判定             データ変換
          |                   |
          +---------+---------+
                    |
                    v
             Training Dataset
```

※図は責務の概念図です。Recoveryは通常のDataset Builder処理とは独立したLifecycle管理機能として動作します。

**今回の合意で特に重要なのは、Raw Dataの収集・検証・保護・評価・学習データ化を、それぞれ独立した責務として整理できたことです。**

これによって、LLMにすべての処理を任せるのではなく、データ構造の検証や参照整合性、機密情報の除去、Sessionの復旧などをPythonプログラムで機械的に実行できる設計になっています。

また、今回明示的に追加した**Validatorの実装は必須要件**です。総まとめから漏らしてはいけない項目として固定します。

今後はこの合意内容を基準に、まずJSON Schemaを正式に定義し、それを基にMarkdown仕様書を改訂してから実装へ進むのが適切です。

なお、この総まとめはD01〜D12の合意内容を統合したものであり、まだ実装完了を意味するものではありません。実装時に検出された矛盾や不足は、必要に応じてSchemaと仕様書へ反映します。