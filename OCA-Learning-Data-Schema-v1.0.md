# OCA Learning Data Beta
# Data Schema Specification v1.0

- **Document ID:** OCA-LD-SCHEMA-001
- **Schema Version:** 1.0
- **Status:** Approved
- **Project:** OCA Learning Data Beta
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

収集項目・評価項目・学習関連パラメータは、データ収集期間中に追加・変更できる設計とする。

項目の意味を変更する場合は、既存項目の意味を変更せず、新しい項目として追加することを原則とする。

過去データの意味が、後から追加された項目によって変わらないようにする。

### 2.4 評価データの独立性

人間による評価情報は実行履歴と分離して保存する。

これにより、同じ実行履歴に対して異なる評価基準・評価者による評価を複数回実施できるようにする。

---

## 3. Sessionの定義

**Sessionとは、ユーザーからの1つの依頼に対するOCAの一連の処理を指す。**

1つのSessionには、複数のModel Interaction、Interpretation、Tool Call、Tool Result、Evaluationが関連付けられる。

例えば、1つの依頼に対してLLMとの通信が複数回発生し、複数のToolが実行された場合でも、同じ依頼に属する一連の処理であれば同一Sessionとして扱う。

### 3.1 SessionとPromptの違い

| 用語 | 定義 |
|---|---|
| Session | 1つのユーザー依頼に対する一連の実行 |
| Prompt | LLMに送信する入力 |
| Model Interaction | LLMへの入力と、その応答を組み合わせた1回の通信 |
| Tool Call | LLMが要求した個別のTool呼び出し |

1つのSessionに複数のModel InteractionおよびTool Callが存在することを許容する。

---

## 4. レコード構造

本仕様では、以下の6種類を基本レコードとして定義する。

| ID | レコード | 主な責務 |
|---|---|---|
| R01 | Session | 実行全体の識別・管理 |
| R02 | Model Interaction | LLMとの入出力履歴 |
| R03 | Interpretation | 依頼の解釈結果 |
| R04 | Tool Call | Tool呼び出し要求 |
| R05 | Tool Result | Tool実行結果 |
| R06 | Evaluation | 人間による評価 |

### 4.1 R01. Session

**責務：実行全体の識別と管理**

1つのユーザー依頼に対するOCAの実行を識別する親レコード。

項目候補：

| 項目 | 内容 |
|---|---|
| `session_id` | Sessionの一意なID |
| `created_at` | 実行開始日時 |
| `completed_at` | 実行終了日時 |
| `status` | 実行状態 |
| `initial_request` | ユーザーの最初の依頼 |
| `model_name` | 使用したモデル |
| `oca_version` | OCAのバージョン |

`initial_request`はSessionの識別・検索に使用する。

実際にLLMへ送信した内容はModel Interactionにも保存する。

### 4.2 R02. Model Interaction

**責務：LLMとの通信内容を記録する**

Ollama APIなどを通じてLLMを1回呼び出すごとに1レコードを作成する。

PromptとAssistant Responseは同一レコードにまとめる。ただし、入力と出力は別フィールドとして保持する。

項目候補：

| 項目 | 内容 |
|---|---|
| `interaction_id` | Interactionの一意なID |
| `session_id` | 所属Session |
| `sequence` | Session内の通信順序 |
| `model_name` | 使用モデル |
| `request_messages` | LLMに送信したmessages |
| `tool_definitions` | LLMに提示したTool定義 |
| `model_parameters` | temperature、context lengthなど |
| `response` | LLMからの応答 |
| `started_at` | 呼び出し開始日時 |
| `completed_at` | 応答取得日時 |
| `status` | 通信の成功・失敗など |

Tool Callingが発生した場合も、その要求を含むAssistant Responseを保存する。

### 4.3 R03. Interpretation

**責務：ユーザー依頼の解釈結果を記録する**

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
| `origin` | データの生成元 |
| `approval_status` | 人間による確認・承認状態 |
| `created_at` | 作成日時 |

Interpretationは1つのSessionに複数存在することを許容する。

過去の解釈を上書きせず、新しい解釈を別レコードとして保存する。

OCA自身が生成した解釈と、人間が確認・修正した正解の解釈は区別する。

### 4.4 R04. Tool Call

**責務：LLMが要求したTool呼び出しを記録する**

LLMが要求したToolの種類、引数、実行順序を保存する。

項目候補：

| 項目 | 内容 |
|---|---|
| `tool_call_id` | Tool Callの一意なID |
| `session_id` | 所属Session |
| `interaction_id` | 呼び出し要求を返したInteraction |
| `sequence` | Session内の実行順序 |
| `tool_name` | Tool名 |
| `arguments` | Toolに渡す引数 |
| `requested_at` | 呼び出し要求日時 |

Tool Callは、Toolの実行結果とは独立して扱う。

これにより、Tool選定・引数構築と、Tool実行の成否を区別して評価できる。

### 4.5 R05. Tool Result

**責務：Toolの実行結果を記録する**

Tool Callに対応する実際の実行結果を保存する。

項目候補：

| 項目 | 内容 |
|---|---|
| `tool_result_id` | Tool Resultの一意なID |
| `session_id` | 所属Session |
| `tool_call_id` | 対応するTool Call |
| `status` | 成功・失敗 |
| `result` | 実行結果 |
| `error` | エラー情報 |
| `started_at` | 実行開始日時 |
| `completed_at` | 実行終了日時 |

Tool CallとTool Resultは原則1対1とする。

将来、リトライや複数実行試行を扱う場合に備え、1つのTool Callに複数の実行結果を関連付けられる拡張性を考慮する。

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

Session、Interpretation、Tool Call、Tool Resultなどを評価対象として指定できるようにする。

同じ対象に対する複数回の評価を許容する。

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
   tool_call_id           tool_call_id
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
| Tool Call | Tool Result | 原則1対1。将来1対多に拡張可能 |
| Evaluation | 評価対象 | `target_type`と`target_id`で指定 |

すべての子レコードは`session_id`を保持し、所属Sessionを識別できるようにする。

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

---

## 7. データ管理上の原則

### 7.1 Raw Dataの保護

Raw Dataは原本として扱い、Dataset生成やSchema変換によって上書きしない。

変換結果は別の出力として生成する。

### 7.2 項目定義の拡張

項目定義は原則として追加方式とする。

過去項目の意味を変更する必要がある場合は、既存項目を残し、新しい項目を追加する。

Schemaで非採用になった項目も、Raw Dataから物理削除しない。

ただし、個人情報・認証情報・秘密情報など、保持自体が許されない情報については、別途マスキング・削除規則を適用する。

### 7.3 SchemaとEvaluation Criteriaの分離

データ構造のバージョンと評価基準のバージョンは別々に管理する。

データ構造が変わらなくても評価基準が変更される可能性があるためである。

### 7.4 IDの一意性

各レコードは一意なIDを持つ。

レコード間の関連付けはIDによって行い、配列内の位置やファイル内の行番号だけに依存しない。

---

## 8. 今後の設計工程

本仕様では基本的なレコードの種類と責務を定義した。

次の工程では、以下を順番に決定する。

| ID | 設計項目 | 内容 |
|---|---|---|
| D01 | 共通項目 | 全レコードに必要な共通項目 |
| D02 | 項目の型 | String、Number、Boolean、Array、Objectなど |
| D03 | 必須・任意 | 各項目の必須条件 |
| D04 | ID仕様 | IDの生成方法と一意性 |
| D05 | 時系列・順序 | Interaction、Tool Callなどの順序管理 |
| D06 | Schema定義形式 | JSONまたはYAML |
| D07 | JSONL保存構造 | レコード種別ごとの保存方法 |
| D08 | Evaluation構造 | 評価基準・評価値・正解データの詳細 |
| D09 | データ検証 | 欠損・重複・不整合・破損への対応 |
| D10 | プライバシー | マスキング・削除・保存対象の制御 |

これらの詳細を決定した後、Schema Manager、Validator、Converter、Dataset Builderなどの実装仕様を策定する。

---

## 9. バージョン履歴

| Version | Status | Description |
|---|---|---|
| 1.0 | Approved | 基本レコード構造、責務、関連付け、Dataset Builderの基本方針を定義 |

**本書はOCA Learning Data Betaにおけるデータ構造の基礎仕様であり、個々のフィールドの型・必須条件・詳細な制約は後続の設計工程で確定する。**