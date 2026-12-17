# OCA Learning Data Beta
# Data Schema Specification v1.2

- **Document ID:** OCA-LD-SCHEMA-001
- **Logical Schema Version:** 1.2
- **Status:** Approved
- **Project:** OCA Learning Data Beta
- **Previous Version:** 1.1
- **Purpose:** OCAの実行履歴を構造化し、将来の教師あり学習およびモデル品質改善に再利用可能なデータセットを構築する。

---

## 1. 目的

本仕様は、OCA（Ollama Coding Agent）の実行履歴を収集・保存するための基本データ構造を定義する。

収集したデータは、人間による評価・検証を経て、将来的なSFT（Supervised Fine-Tuning）やLoRAなどの学習に利用する。

本仕様では、実行履歴を複数種類のレコードに分けて保存し、各レコードをIDによって関連付ける方式を採用する。

また、Raw Dataと学習用データセットを分離し、同じRaw Dataから異なる学習目的に応じたデータセットを生成できる構造とする。

## 2. 基本設計方針

### 2.1 Raw DataとTraining Datasetの分離

以下の3種類を区別する。

| データ | 役割 |
|---|---|
| Raw Data | OCAの実行過程を記録する原本データ |
| Training Record | 特定の学習目的に合わせてRaw Dataから生成するレコード |
| Training Dataset | 学習対象として選別・検証されたTraining Recordの集合 |

Raw Dataを直接学習用に加工・上書きしない。

Training RecordはDataset Builderによって生成する。

### 2.2 レコードの関連付け

各レコードは一意なIDを持つ。

関連するレコードは、共通の`session_id`や個別の参照IDによって関連付ける。

これにより、特定のSessionに属する実行履歴を再構成できるようにする。

### 2.3 拡張性

収集項目・評価項目・学習関連パラメータは、データ収集期間中に追加できる設計とする。

既存項目の意味は変更しない。意味が異なる項目が必要になった場合は、新しい項目として追加する。

項目の非採用は許容するが、Raw Dataから物理削除しないことを原則とする。

過去データの意味が、後から追加された項目によって変わらないようにする。

### 2.4 評価データの独立性

人間による評価情報は実行履歴と分離して保存する。

これにより、同じ実行履歴に対して異なる評価基準・評価者による評価を複数回実施できるようにする。

### 2.5 失敗データの保持

OCAの実行が失敗した場合も、実行履歴をRaw Dataとして保存する。

失敗データは成功データと区別して分類・評価できるようにする。

失敗データは、将来の学習において誤った出力の識別、負例の作成、選好学習などに利用できる可能性がある。

ただし、失敗データを学習時にどのように利用するか、また学習上の重みをどう設定するかはDataset Builderおよび後続の学習設計で決定する。

---

## 3. Sessionの定義

**Sessionとは、ユーザーからの1つの依頼を起点として、OCAが要求・目的を理解し、必要な情報を確定したうえで、開発処理・検証処理を実行し、その処理結果をユーザーに返すまでの一連の処理を指す。**

Sessionは、ユーザー入力1回やLLM通信1回を単位とするものではない。

依頼の分析過程で情報不足、曖昧さ、または推論できない事項が存在する場合、OCAはユーザーに追加情報を要求できる。

その要求とユーザーからの回答は、同一Session内の処理として扱う。

追加情報を受け取った後は、その情報を含めて依頼内容を再解釈し、要求・目的を確定したうえで処理を継続する。

### 3.1 SessionとPromptの違い

| 用語 | 定義 |
|---|---|
| Session | 1つの依頼に対するOCAの処理ライフサイクル全体 |
| Prompt | LLMに送信する入力 |
| Model Interaction | LLMへの入力と、その応答を組み合わせた1回の通信 |
| Tool Call | LLMが要求した個別のTool呼び出し |

1つのSessionには複数のModel Interaction、Interpretation、Tool Call、Tool Resultが存在することを許容する。

ユーザーとの追加情報のやり取りも、Session内の処理として記録する。

### 3.2 Sessionの処理ライフサイクル

```text
[Session開始]
      |
      v
[ユーザーから依頼を受領]
      |
      v
[要求・目的の分析]
      |
      v
[情報不足・曖昧さの検出]
      |
      +---- 不足あり ----> [ユーザーに追加情報を要求]
      |                           |
      |                           v
      |                      [回答を受領]
      |                           |
      |                           +----> [要求・目的の再分析]
      |
      +---- 不足なし
                  |
                  v
            [要求・目的の確定]
                  |
                  v
             [開発処理]
                  |
                  v
             [検証処理]
                  |
                  v
             [処理結果の生成]
                  |
                  v
             [ユーザーへ応答]
                  |
                  v
              [Session終了]
```

### 3.3 追加情報を必要とする場合

追加情報の要求は、通常の依頼処理に含まれる一つのアクションとして扱う。

追加情報を求めるためにSessionを分割しない。

例えば、次のような処理を想定する。

```text
Session S001
    |
    +-- User Request
    |      "READMEを作成してください"
    |
    +-- Model Interaction I001
    |      |
    |      +-- 依頼内容の分析
    |      +-- 情報不足の検出
    |      +-- ask_user Tool Call
    |
    +-- Tool Result
    |      |
    |      +-- ユーザーからの追加情報
    |
    +-- Model Interaction I002
    |      |
    |      +-- 追加情報を含めた再分析
    |      +-- 要求・目的の確定
    |      +-- 開発処理の判断
    |
    +-- Tool Call
    |      |
    |      +-- Read
    |      +-- Edit
    |      +-- Test
    |
    +-- Model Interaction I003
    |      |
    |      +-- 検証結果の確認
    |      +-- 最終応答の生成
    |
    +-- Final Response
```

`ask_user`は追加情報を取得するためのToolの一例である。

実際にどのような方式でユーザーへの質問、回答待ち、回答の受け取りを実装するかは、後続の実装設計で決定する。

この仕様では、追加情報の要求と回答が同一Session内で管理されることを定義する。

### 3.4 Sessionの開始と終了

Sessionは、ユーザーから依頼を受け取った時点で開始する。

ユーザーへの追加情報要求や回答待ちの状態ではSessionを終了しない。

OCAが依頼に対する処理を終え、処理結果をユーザーに返した時点でSessionを終了する。

Sessionの実行状態には、将来的に以下のような状態を表現できる構造を想定する。

- Running
- WaitingForUser
- Completed
- Failed
- Cancelled

具体的な状態名、遷移条件、終了日時の扱いは後続の物理Schema設計で決定する。

---

## 4. レコード構造

本仕様では、以下の6種類を基本レコードとして定義する。

| ID | レコード | 主な責務 |
|---|---|---|
| R01 | Session | 実行全体の識別・管理 |
| R02 | Model Interaction | LLMとの入出力履歴 |
| R03 | Interpretation | OCAによる依頼の解釈結果 |
| R04 | Tool Call | Tool呼び出し要求と実行順序 |
| R05 | Tool Result | Tool実行結果 |
| R06 | Evaluation | 実行履歴に対する評価 |

### 4.1 R01. Session

**責務：実行全体の識別と管理**

1つのユーザー依頼に対するOCAの実行ライフサイクルを識別する親レコード。

項目候補：

| 項目 | 内容 |
|---|---|
| `session_id` | Sessionの一意なID |
| `created_at` | 実行開始日時 |
| `completed_at` | 実行終了日時 |
| `status` | 実行状態 |
| `initial_request` | Session開始時のユーザー依頼 |
| `model_name` | Sessionで使用するLLMのモデル名 |
| `oca_version` | OCAのバージョン |

`initial_request`はSession開始時にユーザーから受け取った依頼内容を保持し、Sessionの識別・検索に使用する。

追加情報の要求とユーザーからの回答は、Session内のModel Interactionおよび関連するTool Call / Tool Resultなどに記録する。

実際にLLMへ送信した内容はModel Interactionにも保存する。

`model_name`はLLM言語モデルの名称を指す。

Model Interactionにも同項目を持たせる場合、Session側はSessionで使用するモデル、Model Interaction側は個々の通信で実際に使用したモデルを示す。

### 4.2 R02. Model Interaction

**責務：LLMとの通信内容を記録する**

Ollama APIなどを通じてLLMを1回呼び出すごとに1レコードを作成する。

PromptとAssistant Responseは同一レコードにまとめる。ただし、入力と出力は別フィールドとして保持する。

項目候補：

| 項目 | 内容 |
|---|---|
| `interaction_id` | Interactionの一意なID |
| `session_id` | 所属Session |
| `sequence` | Session内での通信順序 |
| `model_name` | 実際に使用したLLMのモデル名 |
| `request_messages` | LLMに送信したmessages全体 |
| `tool_definitions` | LLMに提示したTool定義 |
| `model_parameters` | temperature、context lengthなど |
| `response` | LLMからの応答 |
| `started_at` | 呼び出し開始日時 |
| `completed_at` | 応答取得日時 |
| `status` | 通信の成功・失敗など |

`request_messages`には、そのInteractionでLLMに実際に送信したmessages全体を保存する。

初回の依頼だけでなく、過去の会話、追加情報、Tool Resultなどを含む場合も、実際の送信内容を保持する。

Tool Callingが発生した場合も、その要求を含むAssistant Responseを保存する。

### 4.3 R03. Interpretation

**責務：OCAによるユーザー依頼の解釈結果を記録する**

OCAが依頼をどのように理解し、どのような要件・制約・タスクに分解したかを記録する。

項目候補：

| 項目 | 内容 |
|---|---|
| `interpretation_id` | Interpretationの一意なID |
| `session_id` | 所属Session |
| `interaction_id` | 解釈を生成したInteraction |
| `requirements` | 抽出した要件 |
| `constraints` | 制約条件 |
| `tasks` | 分解したタスク |
| `assumptions` | OCAが置いた仮定 |
| `ambiguities` | 解釈できなかった点 |
| `created_at` | 作成日時 |

Interpretationは1つのSessionに複数存在することを許容する。

過去の解釈を上書きせず、新しい解釈を別レコードとして保存する。

本レコードには、OCA自身が生成した解釈のみを保存する。

人間が解釈・修正した内容や、正解として作成した解釈を本レコードに混在させない。

OCAの解釈が誤っていた場合は、その解釈を失敗データとして扱い、Evaluationによって評価・分類する。

ユーザーによる追加情報や回答は、同一Session内のユーザー入力として記録する。これらの情報を人間が作成したInterpretationとして保存することはしない。

OCAは追加情報を受け取った後、必要に応じて新しいInterpretationを生成する。

### 4.4 R04. Tool Call

**責務：LLMが要求したTool呼び出しと、その実行順序を記録する**

LLMが要求したToolの種類、引数、実行順序を保存する。

項目候補：

| 項目 | 内容 |
|---|---|
| `tool_call_record_id` | データ収集システム内での一意なID |
| `provider_tool_call_id` | LLM APIが返したTool Call ID（任意） |
| `session_id` | 所属Session |
| `interaction_id` | 呼び出し要求を返したInteraction |
| `sequence` | Session内でのTool実行順序 |
| `tool_name` | Tool名 |
| `arguments` | Toolに渡す引数 |
| `requested_at` | 呼び出し要求日時 |

`tool_call_record_id`はデータ収集システムが管理するIDであり、`provider_tool_call_id`とは区別する。

#### Sequenceの定義

`sequence`は、**Session内におけるToolの実際の実行順序**を表す。

LLMがToolを要求した順序だけを意味するものではない。

例えば、以下のような開発フローを記録する。

```text
Sequence 1: 元ファイルを読む
       |
       v
Sequence 2: ファイルを変更する
       |
       v
Sequence 3: テストを実行する
       |
       v
Sequence 4: 変更内容を検証する
       |
       v
Sequence 5: Commitする
```

前段の作業結果を次の作業が利用するような逐次的な開発フローを想定し、Toolの実行順序を学習・評価対象とする。

Sequenceは、単に処理履歴を並べるためだけではなく、以下の評価に利用する。

- 実行順序が適切だったか。
- 不要なTool呼び出しが含まれていないか。
- 必要なTool呼び出しが不足していないか。
- 順序の変更によって処理効率を改善できるか。
- 前段の処理結果を正しく利用しているか。

Toolの並列実行は現時点の基本設計では対象とせず、逐次実行を前提とする。

将来、並列実行を扱う必要が生じた場合は、Sequenceの意味を維持したまま、依存関係や実行時間を表現できるよう拡張する。

なお、同一Tool Callに対して複数回の実行試行が発生する場合、Tool Call単位の`sequence`と実際の各試行の実行順序との関係については、後続の時系列・順序設計で明確化する。

### 4.5 R05. Tool Result

**責務：Toolの実行結果を記録する**

Tool Callに対応する実際の実行結果を保存する。

項目候補：

| 項目 | 内容 |
|---|---|
| `tool_result_id` | Tool Resultの一意なID |
| `session_id` | 所属Session |
| `tool_call_record_id` | 対応するTool CallのID |
| `attempt_number` | 実行試行番号 |
| `status` | 成功・失敗 |
| `result` | 実行結果 |
| `error` | エラー情報 |
| `started_at` | 実行開始日時 |
| `completed_at` | 実行終了日時 |

Tool CallとTool Resultは、通常は1対1とする。

ただし、同一Tool Callに対してリトライが行われた場合、実行試行ごとに別のTool Resultを作成する。

例：

```text
Tool Call T001
    |
    +-- Tool Result R001
    |       +-- attempt_number: 1
    |       +-- status: Failed
    |
    +-- Tool Result R002
            +-- attempt_number: 2
            +-- status: Succeeded
```

これにより、Toolの呼び出し要求と、実際の実行試行を区別して記録できる。

Toolの再要求によって新しいTool Callが発生した場合は、別のTool Callとして記録する。

ユーザーへの追加情報要求をToolとして実装する場合、その呼び出しと回答の受け取りもTool Call / Tool Resultとして記録できる構造とする。

具体的な記録方式は、追加情報要求Toolの実装方式が決まった段階で確定する。

### 4.6 R06. Evaluation

**責務：実行履歴や個別処理に対する評価を記録する**

人間による評価結果を保存する。

項目候補：

| 項目 | 内容 |
|---|---|
| `evaluation_id` | Evaluationの一意なID |
| `session_id` | 所属Session |
| `target_type` | 評価対象の種類 |
| `target_id` | 評価対象のID |
| `evaluation_criteria_version` | 評価基準のバージョン |
| `criteria_results` | 評価項目と評価結果 |
| `evaluator` | 評価者 |
| `evaluated_at` | 評価日時 |
| `comments` | 評価理由・補足 |

評価対象はSessionだけに限定しない。

以下を評価対象として指定できるようにする。

- Session
- Model Interaction
- Interpretation
- Tool Call
- Tool Result

同じ対象に対する複数回の評価を許容する。

失敗データについてもEvaluationを作成し、失敗の種類や程度を記録する。

将来、失敗データを負例や選好学習用データとして利用できるようにする。

なお、評価結果の数値表現や学習時の重み付け方法は、後続の評価データ構造および学習設計で決定する。

---

## 5. レコード間の関連付け

### 5.1 基本構造

```text
                    Session
                   session_id
                       |
       +---------------+----------------+
       |               |                |
       v               v                v
 Model Interaction  Interpretation   Evaluation
 interaction_id    interpretation_id evaluation_id
       |               |                |
       |               |                +-- target_type
       |               |                +-- target_id
       |               |
       |               +-- requirements
       |               +-- constraints
       |               +-- tasks
       |
       +----------------------+
       |                      |
       v                      v
    Tool Call              Tool Call
 tool_call_record_id   tool_call_record_id
       |                      |
       v                      v
   Tool Result             Tool Result
  tool_result_id          tool_result_id
```

### 5.2 関連付けの一覧

| 親レコード | 子レコード | 関係 |
|---|---|---|
| Session | Model Interaction | 1対多 |
| Session | Interpretation | 1対多 |
| Session | Tool Call | 1対多 |
| Session | Evaluation | 1対多 |
| Model Interaction | Tool Call | 1対多 |
| Tool Call | Tool Result | 通常1対1。リトライ時は1対多 |
| Evaluation | 評価対象 | `target_type`と`target_id`で指定 |

すべての子レコードは`session_id`を保持し、所属Sessionを識別できるようにする。

追加情報の要求と回答によってSessionを分割しないため、追加情報の取得を目的としたSession間の親子関係は基本設計に含めない。

---

## 6. Dataset Builder

Dataset Builderは、Raw Dataから目的に応じたTraining Recordを生成する機能である。

SQLのSELECTやJOINに近い考え方で、IDを使って関連レコードを取得し、必要な情報を抽出・再構成する。

ただし、単純なデータ抽出に限定せず、以下の処理を担当する。

1. 対象レコードの選択
2. IDによる関連レコードの取得
3. 必要項目の抽出
4. データの整形・変換
5. 学習用レコードの生成
6. データ品質の検証
7. Training Datasetへの出力

### 6.1 学習目的の例

| Dataset | 学習対象 | 主な入力・出力 |
|---|---|---|
| Dataset A | 依頼解釈 | User Request → Requirements / Tasks |
| Dataset B | Tool選定 | Requirements → Tool Selection / Sequence |
| Dataset C | Tool実行 | Tool Selection → Arguments |
| Dataset D | エージェント全体 | User Request → Execution Trajectory / Final Result |

同一SessionのRaw Dataから複数種類のDatasetを生成できること。

学習目的に応じて必要なレコードだけを抽出し、Training Recordとして再構成する。

Raw Data自体は変更しない。

### 6.2 学習データの採用条件

Raw Dataが存在することや、Tool実行が成功したことだけを理由に、学習データとして採用してはならない。

Dataset Builderは、学習用レコードの生成時に、少なくとも以下を考慮できる構造とする。

- Sessionの実行状態
- Evaluationの有無
- 評価結果
- 人間による承認状態
- 失敗データか成功データか
- データ品質検証の結果
- 対象とする学習目的

OCA自身が生成した出力と、評価によって学習利用が承認されたデータは区別する。

失敗データは成功データと混同せず、負例や選好学習など、目的に適した形式に変換できるようにする。

具体的な採用条件、評価値、重み付け方法は後続の設計工程で定義する。

---

## 7. データ管理上の原則

### 7.1 Raw Dataの保護

Raw Dataは原本として扱い、Dataset生成やSchema変換によって上書きしない。

変換結果は別の出力として生成する。

### 7.2 項目定義の拡張

項目定義は原則として追加方式とする。

- 新しい項目は追加できる。
- 既存項目の意味は変更しない。
- 意味が異なる項目は新しい名前で追加する。
- 項目の非採用は許容するが、Raw Dataからは削除しない。
- 保持禁止情報は例外としてマスキング・削除する。

項目の説明や補足情報の改善は許容するが、既存データの意味に影響する変更は行わない。

### 7.3 SchemaとEvaluation Criteriaの分離

データ構造のバージョンと評価基準のバージョンは別々に管理する。

データ構造が変わらなくても評価基準が変更される可能性があるためである。

### 7.4 IDの一意性

各レコードは一意なIDを持つ。

レコード間の関連付けはIDによって行い、配列内の位置やファイル内の行番号だけに依存しない。

データ収集システムが発行する内部IDと、外部APIなどが発行するIDは区別する。

---

## 8. Schema Versionの管理

本書のVersion 1.2は、レコードの種類、責務、関連付けを定義する論理データモデルのバージョンである。

実際の保存形式、項目の型、必須条件などを定義する物理Schemaとは区別する。

| バージョン | 対象 | 内容 |
|---|---|---|
| Document Version | 文書 | 仕様書そのものの変更履歴 |
| Logical Schema Version | 論理構造 | レコードの種類・責務・関連付け |
| Physical Schema Version | 物理構造 | JSON/YAML定義、型、必須条件、制約 |

今回のv1.2ではLogical Schemaを更新する。

Physical Schemaは後続の設計工程で定義する。

---

## 9. 今後の設計工程

本仕様では基本的なレコードの種類と責務、関連付けを定義した。

次の工程では、以下を順番に決定する。

| ID | 設計項目 | 内容 |
|---|---|---|
| D01 | 共通項目 | 全レコードに必要な共通項目 |
| D02 | 項目の型 | String、Number、Boolean、Array、Objectなど |
| D03 | 必須・任意 | 各項目の必須条件 |
| D04 | ID仕様 | IDの生成方法と一意性 |
| D05 | 時系列・順序 | Interaction、Tool Call、Tool Resultなどの順序管理。リトライ時の実行順序を含む |
| D06 | Schema定義形式 | JSONまたはYAML |
| D07 | JSONL保存構造 | レコード種別ごとの保存方法 |
| D08 | Evaluation構造 | 評価基準・評価値・失敗分類・正解データの詳細 |
| D09 | データ検証 | 欠損・重複・不整合・破損への対応 |
| D10 | プライバシー | マスキング・削除・保存対象の制御 |
| D11 | Sessionライフサイクル | Sessionの開始・継続・終了、追加情報要求、ユーザー回答待ちの状態管理 |
| D12 | 学習データ採用条件 | 成功・失敗データの分類と採用基準 |

これらの詳細を決定した後、Schema Manager、Validator、Converter、Dataset Builderなどの実装仕様を策定する。

---

## 10. バージョン履歴

| Version | Status | Description |
|---|---|---|
| 1.0 | Superseded | 基本レコード構造、責務、関連付け、Dataset Builderの基本方針を定義 |
| 1.1 | Superseded | Interpretationの責務、Tool Sequence、Sessionの単位と関連付け、失敗データの扱い、Schema Versionの意味を明確化 |
| 1.2 | Approved | Sessionを依頼から最終応答までの処理ライフサイクル全体として再定義。追加情報の要求・回答を同一Session内で扱う構造に変更 |

**本書はOCA Learning Data Betaにおける論理データモデルの基礎仕様であり、個々のフィールドの型・必須条件・詳細な制約は後続の設計工程で確定する。**