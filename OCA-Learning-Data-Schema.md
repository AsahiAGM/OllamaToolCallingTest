# OCA Learning Data Beta
# Data Schema Specification

- **Document ID:** OCA-LD-SCHEMA-001
- **Logical Schema Version:** 1.3
- **Status:** Approved
- **Project:** OCA Learning Data Beta
- **Previous Version:** 1.2
- **Purpose:** OCAの実行履歴を構造化し、人間による評価・検証を通じて、将来の教師あり学習およびモデル品質改善に再利用可能なデータセットを継続的に構築する。

---

## 1. 目的

本仕様は、OCA（Ollama Coding Agent）の実行履歴を収集・保存するための基本データ構造を定義する。

収集したデータは、人間による評価・検証を経て、将来的なSFT（Supervised Fine-Tuning）やLoRAなどの学習に利用する。

本仕様では、Raw Dataと学習用データセットを分離し、同じRaw Dataから異なる学習目的に応じたデータセットを生成できる構造とする。

また、Sessionとして成立しなかった依頼の情報も、学習上の価値がある場合はRaw Dataとして保存できるようにする。

## 2. 基本設計方針

### 2.1 Raw DataとTraining Datasetの分離

以下の3種類を区別する。

| データ | 役割 |
|---|---|
| Raw Data | OCAの処理過程および関連する対話を記録する原本データ |
| Training Record | 特定の学習目的に合わせてRaw Dataから生成するレコード |
| Training Dataset | 学習対象として選別・検証されたTraining Recordの集合 |

Raw Dataを直接学習用に加工・上書きしない。

Training RecordはDataset Builderによって生成する。

### 2.2 レコードの関連付け

各レコードは一意なIDを持つ。

関連するレコードは、共通のIDや個別の参照IDによって関連付ける。

これにより、Sessionに属する実行履歴と、Session成立前の対話履歴をそれぞれ再構成できるようにする。

### 2.3 拡張性

収集項目・評価項目・学習関連パラメータは、データ収集期間中に追加できる設計とする。

既存項目の意味は変更しない。意味が異なる項目が必要になった場合は、新しい項目として追加する。

項目の非採用は許容するが、Raw Dataから物理削除しないことを原則とする。

過去データの意味が、後から追加された項目によって変わらないようにする。

### 2.4 評価データの独立性

人間による評価情報は実行履歴と分離して保存する。

これにより、同じ実行履歴に対して異なる評価基準・評価者による評価を複数回実施できるようにする。

### 2.5 失敗データの保持

OCAの処理が失敗した場合も、学習上の価値がある実行履歴はRaw Dataとして保存する。

失敗データは成功データと区別して分類・評価できるようにする。

失敗データは、将来の学習において誤った出力の識別、負例の作成、選好学習などに利用できる可能性がある。

ただし、失敗データを学習時にどのように利用するか、また学習上の重みをどう設定するかはDataset Builderおよび後続の学習設計で決定する。

### 2.6 Session成立前データの保持

Sessionとして成立しなかった依頼であっても、その過程には学習上の価値がある。

例えば、要求・目的が不明確な依頼に対してOCAがどのような質問を行い、どのように情報を整理しようとしたかは、依頼解釈や情報収集能力の改善に利用できる。

そのため、Session成立前の対話をSessionに含めることはしないが、Sessionとは独立したRaw Dataとして保存する。

Sessionの成立と、学習データとしての保存可否は別の判断とする。

---

## 3. Sessionの定義

**Sessionとは、ユーザーからの依頼について要件・目的が確定したプロンプトを起点として、OCAがToolCallingTaskを設計し、開発処理・検証処理を実行し、その処理結果をユーザーに返すまでの一連の処理を指す。**

Sessionは、ユーザー入力1回やLLM通信1回を単位とするものではない。

また、ユーザーから依頼を受け取った時点で必ずSessionが成立するわけではない。

要件・目的が不明確であり、必要な情報を確定できない場合は、Sessionを開始しない。

### 3.1 Session成立条件

Sessionが成立するためには、少なくとも以下が確定している必要がある。

- ユーザーの要求
- 達成すべき目的
- ToolCallingTaskを設計するために必要な情報

これらが確定したプロンプトをSessionの開始入力とする。

Session成立前に追加情報の要求や回答が発生した場合、その対話はSessionには含めず、Session成立前データとして保存する。

### 3.2 SessionとPromptの違い

| 用語 | 定義 |
|---|---|
| Session | 要件・目的が確定した依頼に対するOCAの処理ライフサイクル全体 |
| Prompt | LLMに送信する入力 |
| Confirmed Prompt | Sessionを成立させるための要件・目的が確定したプロンプト |
| Model Interaction | LLMへの入力と、その応答を組み合わせた1回の通信 |
| Tool Calling Task | 確定した要求・目的を達成するために設計されたTool実行計画 |
| Tool Call | LLMが要求した個別のTool呼び出し |

1つのSessionには複数のModel Interaction、Interpretation、Tool Call、Tool Resultが存在することを許容する。

### 3.3 Session成立前の処理

Session成立前の処理は、通常の依頼受付・要求明確化の過程として扱う。

例えば、以下のような処理を想定する。

```text
[ユーザーから依頼を受領]
          |
          v
[要求・目的の分析]
          |
          v
[情報不足・曖昧さの検出]
          |
          +---- 不足あり
          |        |
          |        v
          |   [追加情報を要求]
          |        |
          |        v
          |   [ユーザーの回答]
          |        |
          |        +----> [要求・目的の再分析]
          |
          +---- 不足なし
                   |
                   v
             [要求・目的の確定]
                   |
                   v
             [Confirmed Prompt]
                   |
                   v
              [Session成立]
```

Session成立前の対話は、Sessionとは独立したRaw Dataとして保存する。

要件・目的を明確化できずに処理が終了した場合も、Sessionは作成しない。ただし、その対話履歴はRaw Dataとして保持する。

Session成立前の対話をどのようなレコード構造で保存するかは、R00および後続の物理Schema設計で定義する。

### 3.4 Session内の処理ライフサイクル

```text
[Session成立]
      |
      v
[Confirmed Prompt]
      |
      v
[要求・目的の解釈]
      |
      v
[ToolCallingTaskの設計]
      |
      v
[Toolの実行]
      |
      v
[実装・開発処理]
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

Session成立後の追加情報要求については、Sessionを分割せず、同一Session内の処理として扱う。

ただし、Session成立前の情報収集と、Session成立後の開発処理における情報確認は区別する。

### 3.5 Sessionの終了条件

Sessionの終了は、以下の2種類とする。

| Status | 意味 | 終端状態 |
|---|---|---|
| Running | Session内の処理を実行中 | いいえ |
| Completed | 計画された処理がすべて完了した | はい |
| Interrupted | 処理完了前に何らかの理由で中断された | はい |

Sessionは、以下のいずれかで終了する。

1. 計画された処理がすべて完了した場合は `Completed` とする。
2. 処理を完了する前に中断された場合は `Interrupted` とする。

中断理由は、後続の物理Schema設計で記録項目を定義する。

Session成立前に要求・目的を確定できずに終了した場合は、Sessionとして成立していないため、このStatusの対象外とする。

---

## 4. レコード構造

本仕様では、Session内の基本レコードとして以下の6種類を定義する。

加えて、Session成立前の対話を保存するための補助的なRaw Dataレコードを定義する。

| ID | レコード | 主な責務 |
|---|---|---|
| R00 | Pre-Session Interaction | Session成立前の依頼明確化・追加情報取得の履歴 |
| R01 | Session | 実行全体の識別・管理 |
| R02 | Model Interaction | LLMとの入出力履歴 |
| R03 | Interpretation | OCAによる依頼の解釈結果 |
| R04 | Tool Call | 実際に実行されたToolの呼び出し情報 |
| R05 | Tool Result | Toolの実行結果 |
| R06 | Evaluation | 実行履歴に対する評価 |

R00はSessionに属さない独立したRaw Dataであり、R01〜R06のSession関連レコードとは区別する。

### 4.1 R00. Pre-Session Interaction

**責務：Session成立前の対話・要求明確化の過程を記録する**

ユーザーから依頼を受け取ってから、要件・目的が確定するまでの対話履歴を保存する。

Sessionとして成立しなかった依頼も保存対象とする。

記録対象の例：

- 最初にユーザーから受け取った依頼
- OCAが生成した追加情報要求
- ユーザーからの追加回答
- OCAによる再分析
- 要求・目的が確定したかどうか
- Sessionが成立したかどうか

項目候補：

| 項目 | 内容 |
|---|---|
| `pre_session_id` | Pre-Session Interactionの一意なID |
| `created_at` | 対話開始日時 |
| `completed_at` | 対話終了日時 |
| `status` | 対話の状態 |
| `initial_request` | 最初に受け取った依頼 |
| `interactions` | 対話の入出力履歴 |
| `confirmed_prompt` | 確定したプロンプト。確定しなかった場合は存在しない |
| `session_id` | 成立したSessionのID。Sessionが成立しなかった場合は存在しない |
| `model_name` | 使用したLLMモデル名 |

具体的なフィールドの型、必須条件、対話履歴の分割方法は後続の物理Schema設計で決定する。

Session成立前の履歴とSession成立後の実行履歴を混在させない。

Sessionが成立した場合は、Pre-Session InteractionとSessionをIDで関連付ける。

Sessionが成立しなかった場合は、Pre-Session Interaction単独で保存できる構造とする。

このレコードは、依頼解釈、曖昧な要求への対応、情報収集、追加質問の適切性などの学習に利用できる。

### 4.2 R01. Session

**責務：実行全体の識別と管理**

1つの確定済みプロンプトに対するOCAの実行ライフサイクルを識別する親レコード。

項目候補：

| 項目 | 内容 |
|---|---|
| `session_id` | Sessionの一意なID |
| `created_at` | Session開始日時 |
| `completed_at` | Session終了日時 |
| `status` | Running / Completed / Interrupted |
| `initial_request` | Session開始時の確定済みプロンプト |
| `model_name` | Sessionで使用するLLMのモデル名 |
| `oca_version` | OCAのバージョン |
| `pre_session_id` | 成立前対話との関連ID。該当する場合のみ |

`initial_request`には、Sessionを成立させた確定済みプロンプトを保持する。

Session成立前の最初の依頼内容とは区別する。最初の依頼はR00に保存する。

`completed_at`は正常終了だけでなく、Interruptedを含むSessionの終了日時を示す。

`model_name`はLLM言語モデルの名称を指す。

Model Interactionにも同項目を持たせる場合、Session側はSessionで使用するモデル、Model Interaction側は個々の通信で実際に使用したモデルを示す。

### 4.3 R02. Model Interaction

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

Tool Callingが発生した場合も、その要求を含むAssistant Responseを保存する。

### 4.4 R03. Interpretation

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

### 4.5 R04. Tool Call

**責務：実際に実行されたToolの呼び出し情報と実行順序を記録する**

Toolの呼び出し要求だけではなく、実際に実行されたToolを記録対象とする。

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

`sequence`は、Session内における実際に実行されたToolの順序を表す。

LLMがToolを要求した順序だけを意味するものではない。

基本設計では、A → B → Cのような計画された逐次実行を前提とする。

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

Toolの実行基盤上の失敗によって実際の実行が成立しなかった試行は、Tool CallおよびTool ResultのRaw Dataとして記録しない。

Toolの実行が成立した場合にのみTool Callを記録する。

Toolの実行基盤上のリトライは、成功するまで実行することを基本とする。失敗試行は本SchemaのTool実行履歴には含めない。

この方針は、Toolの実行基盤上の失敗と、Toolが正常に実行された結果として返す処理上の失敗を区別するものである。

例えば、テスト実行Toolが正常に実行され、テスト結果として失敗を返した場合、そのTool実行と結果は記録対象である。

Toolの実行結果として返された失敗は、OCAが計画・実装・検証を判断するための重要なデータとして保持する。

Sequenceは以下の評価に利用する。

- 実行順序が適切だったか。
- 不要なTool呼び出しが含まれていないか。
- 必要なTool呼び出しが不足していないか。
- 順序の変更によって処理効率を改善できるか。
- 前段の処理結果を正しく利用しているか。

Toolの並列実行は現時点の基本設計では対象とせず、逐次実行を前提とする。

将来、並列実行を扱う必要が生じた場合は、依存関係や実行時間を表現できるよう拡張する。

### 4.6 R05. Tool Result

**責務：実際に実行されたToolの結果を記録する**

Tool Callに対応する実行結果を保存する。

項目候補：

| 項目 | 内容 |
|---|---|
| `tool_result_id` | Tool Resultの一意なID |
| `session_id` | 所属Session |
| `tool_call_record_id` | 対応するTool CallのID |
| `status` | Tool実行の成立状態 |
| `result` | 実行結果 |
| `error` | 実行結果に含まれるエラー情報 |
| `started_at` | 実行開始日時 |
| `completed_at` | 実行終了日時 |

Tool CallとTool Resultは原則として1対1とする。

Toolの実行基盤上の失敗試行は記録対象外とし、実際に実行されたToolの結果を記録する。

`status`はToolの実行自体が成立したかどうかを示す。

Toolが正常に実行されたうえで、処理結果として失敗を返した場合は、その失敗内容を`result`または`error`に保持する。

例えば、テスト実行Toolが正常に動作したものの、テストが失敗した場合はTool Resultを保存する。

Toolの実行失敗と、Toolが返す処理結果の失敗を混同しない。

### 4.7 R06. Evaluation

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

評価結果の数値表現や学習時の重み付け方法は、後続の評価データ構造および学習設計で決定する。

---

## 5. レコード間の関連付け

### 5.1 基本構造

```text
              Pre-Session Interaction
                  pre_session_id
                       |
                       | Session成立時のみ関連付け
                       v
                    Session
                   session_id
                       |
       +---------------+----------------+
       |               |                |
       v               v                v
 Model Interaction  Interpretation   Evaluation
 interaction_id    interpretation_id evaluation_id
       |                                |
       |                                +-- target_type
       |                                +-- target_id
       |
       v
    Tool Call
 tool_call_record_id
       |
       v
   Tool Result
  tool_result_id
```

Pre-Session InteractionはSessionに属する子レコードではない。

Sessionが成立した場合に限り、両者をIDによって関連付ける。

Sessionが成立しなかった場合も、Pre-Session Interactionは独立したRaw Dataとして保存できる。

### 5.2 関連付けの一覧

| 親レコード | 子レコード | 関係 |
|---|---|---|
| Pre-Session Interaction | Session | Session成立時のみ関連付け |
| Session | Model Interaction | 1対多 |
| Session | Interpretation | 1対多 |
| Session | Tool Call | 1対多 |
| Session | Evaluation | 1対多 |
| Model Interaction | Tool Call | 1対多 |
| Tool Call | Tool Result | 原則1対1 |
| Evaluation | 評価対象 | `target_type`と`target_id`で指定 |

すべてのSession関連レコードは`session_id`を保持し、所属Sessionを識別できるようにする。

Pre-Session Interactionは独立したIDを持ち、Sessionの成立有無にかかわらず識別できるようにする。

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
| Dataset D | エージェント全体 | Confirmed Prompt → Execution Trajectory / Final Result |
| Dataset E | 依頼明確化 | Ambiguous Request → Clarification Interaction / Confirmed Prompt |

Session成立前のデータは、Sessionが成立しなかった場合もDataset Eなどの学習目的に利用できる。

Sessionが成立した場合は、Pre-Session InteractionとSessionを関連付け、要求明確化から実行までのデータを再構成することも可能とする。

同一のRaw Dataから複数種類のDatasetを生成できること。

学習目的に応じて必要なレコードだけを抽出し、Training Recordとして再構成する。

Raw Data自体は変更しない。

### 6.2 学習データの採用条件

Raw Dataが存在することや、Tool実行が成功したことだけを理由に、学習データとして採用してはならない。

Dataset Builderは、学習用レコードの生成時に、少なくとも以下を考慮できる構造とする。

- Sessionの成立有無
- Sessionの実行状態
- Evaluationの有無
- 評価結果
- 人間による承認状態
- 失敗データか成功データか
- データ品質検証の結果
- 対象とする学習目的

Sessionとして成立していないデータであっても、学習目的に適合し、品質が確認できる場合は採用可能とする。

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

本書のVersion 1.3は、レコードの種類、責務、関連付けを定義する論理データモデルのバージョンである。

実際の保存形式、項目の型、必須条件などを定義する物理Schemaとは区別する。

| バージョン | 対象 | 内容 |
|---|---|---|
| Document Version | 文書 | 仕様書そのものの変更履歴 |
| Logical Schema Version | 論理構造 | レコードの種類・責務・関連付け |
| Physical Schema Version | 物理構造 | JSON/YAML定義、型、必須条件、制約 |

今回のv1.3ではLogical Schemaを更新する。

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
| D05 | 時系列・順序 | Interaction、Tool Call、Tool Resultなどの順序管理 |
| D06 | Schema定義形式 | JSONまたはYAML |
| D07 | JSONL保存構造 | レコード種別ごとの保存方法 |
| D08 | Evaluation構造 | 評価基準・評価値・失敗分類・正解データの詳細 |
| D09 | データ検証 | 欠損・重複・不整合・破損への対応 |
| D10 | プライバシー | マスキング・削除・保存対象の制御 |
| D11 | Sessionライフサイクル | Sessionの成立条件・開始・継続・終了および中断管理 |
| D12 | 学習データ採用条件 | 成功・失敗データおよびSession成立前データの分類と採用基準 |

これらの詳細を決定した後、Schema Manager、Validator、Converter、Dataset Builderなどの実装仕様を策定する。

---

## 10. バージョン履歴

| Version | Status | Description |
|---|---|---|
| 1.0 | Superseded | 基本レコード構造、責務、関連付け、Dataset Builderの基本方針を定義 |
| 1.1 | Superseded | Interpretationの責務、Tool Sequence、Sessionの単位と関連付け、失敗データの扱い、Schema Versionの意味を明確化 |
| 1.2 | Superseded | Sessionを依頼から最終応答までの処理ライフサイクル全体として再定義。追加情報の要求・回答を同一Session内で扱う構造に変更 |
| 1.3 | Approved | Session成立条件を要件・目的が確定したプロンプトの成立時点に変更。Session成立前の対話を独立したRaw Dataとして保存する構造を追加。Tool実行基盤上の失敗試行を記録対象から除外し、実行されたToolと結果を原則1対1で記録する方針に変更。Session状態をRunning / Completed / Interruptedに整理 |

**本書はOCA Learning Data Betaにおける論理データモデルの基礎仕様であり、個々のフィールドの型・必須条件・詳細な制約は後続の設計工程で確定する。**