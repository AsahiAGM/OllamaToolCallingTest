# OCA Learning Data Beta
# Data Schema Specification

- **Document ID:** OCA-LD-SCHEMA-001
- **Version:** 1.4.1
- **Status:** Draft
- **Project:** OCA Learning Data Beta
- **Previous Version:** 1.4
- **Purpose:** OCAの実行過程と成果物を構造化して記録し、人間による評価・検証を通じて、将来の教師あり学習およびモデル品質改善に再利用可能なデータセットを継続的に構築する。

---

## 1. 目的

本仕様は、OCA（Ollama Coding Agent）の実行過程と成果物を収集・保存するための基本データ構造を定義する。

収集したRaw Dataは、人間による評価・検証を経て、将来的なSFT（Supervised Fine-Tuning）やLoRAなどの学習に利用する。

本仕様では、Raw Dataと学習用データセットを分離し、同じRaw Dataから異なる学習目的に応じたデータセットを生成できる構造とする。

Sessionの成立・不成立、正常終了・異常終了・中断は、データの保存可否とは別に管理する。

Sessionとして成立しなかった場合や、正常終了しなかった場合も、Raw Dataとして記録する。ただし、Sessionの失敗を自動的にOCAの学習対象とすることはしない。

## 2. 基本設計方針

### 2.1 Raw DataとTraining Datasetの分離

以下の3種類を区別する。

| データ | 役割 |
|---|---|
| Raw Data | OCAの処理過程および関連する対話・実行情報を記録する原本データ |
| Training Record | 特定の学習目的に合わせてRaw Dataから生成するレコード |
| Training Dataset | 学習対象として選別・検証されたTraining Recordの集合 |

Raw Dataを直接学習用に加工・上書きしない。

Training RecordはDataset Builderによって生成する。

### 2.2 Sessionを中心としたレコード管理

Sessionは、データ管理上の共通単位である。

Session IDはユーザーから依頼を受け付けた時点で発行する。要件・目的が確定してSessionが成立するかどうかは、その後の処理によって決まる。

したがって、Sessionの成立前後にかかわらず、同一のSession IDを使用する。

すべてのRaw Dataレコードは`session_id`を保持し、どのSessionに属するデータなのかを識別できるようにする。

各RレコードはSessionを共通の親とする子レコードであり、R00とR01のようなレコード間に親子関係を定義しない。

レコード間の参照が必要な場合は、各レコードが持つ個別IDを利用する。

### 2.3 拡張性

収集項目・評価項目・学習関連パラメータは、データ収集期間中に追加できる設計とする。

既存項目の意味は変更しない。意味が異なる項目が必要になった場合は、新しい項目として追加する。

項目の非採用は許容するが、Raw Dataから物理削除しないことを原則とする。

過去データの意味が、後から追加された項目によって変わらないようにする。

### 2.4 評価データの独立性

人間による評価情報は実行履歴と分離して保存する。

同じSessionに対して異なる評価基準・評価者による評価を複数回実施できる構造とする。

評価対象はSession全体と最終成果物に限定する。

個々のModel Interaction、Interpretation、Tool Call、Tool Resultに対する個別評価は、本仕様の対象外とする。

### 2.5 Sessionの失敗と学習データの区別

Sessionの正常終了・異常終了・中断は、処理ライフサイクルの状態を示す。

これらの状態だけで学習データとしての採否を決定しない。

特に、Sessionの異常終了や中断を、そのままOCAの学習用負例として扱わない。

OCAの能力を評価するための中心的な情報は、Session終了後の成果物が要求された目的・要件を達成しているかどうかである。

### 2.6 Session成立前データの保持

Session成立前の依頼明確化・追加情報取得の過程もRaw Dataとして保存する。

要件・目的を確定できずSessionが成立しなかった場合も、Session IDを持つ管理単位として記録する。

Sessionの成立有無によってSession IDや共通メタデータの扱いを変更しない。

---

## 3. Sessionの定義

**Sessionとは、ユーザーからの1つの依頼に対して発行される一連の処理管理単位であり、要件・目的の明確化から、ToolCallingTaskの設計、開発・検証処理、最終応答までを管理する単位である。**

Session IDは依頼受付時点で発行する。

ただし、Sessionとして処理を開始するためには、要件・目的が確定していなければならない。

要件・目的を確定できなかった場合は、Session不成立として扱う。

### 3.1 Session IDの発行と成立

Session IDの発行とSessionの成立は異なる。

| 概念 | 意味 |
|---|---|
| Session IDの発行 | ユーザーから依頼を受け付け、その依頼を管理するIDを割り当てること |
| Session成立 | 要件・目的が確定し、ToolCallingTaskを設計できる状態になること |
| Session終了 | 正常終了・異常終了・中断のいずれかによって処理を終えること |

Session IDは依頼受付時点で発行するため、Session不成立の場合もIDは存在する。

Session成立前の対話とSession成立後の処理は、同一のSession IDで管理する。

### 3.2 Session成立条件

Sessionが成立するためには、少なくとも以下が確定している必要がある。

- ユーザーの要求
- 達成すべき目的
- ToolCallingTaskを設計するために必要な情報

これらが確定したプロンプトをSessionの開始入力とする。

要件・目的が不明確な場合は、追加情報を要求して明確化を試みる。

必要な情報を確定できないまま処理を終了した場合、Sessionは不成立とする。

### 3.3 SessionとPromptの違い

| 用語 | 定義 |
|---|---|
| Session | 1つの依頼に対する処理管理単位 |
| Prompt | LLMに送信する入力 |
| Confirmed Prompt | Sessionを成立させるための要件・目的が確定したプロンプト |
| Model Interaction | LLMへの入力と、その応答を組み合わせた1回の通信 |
| ToolCalling Task | 確定した要求・目的を達成するために設計されたTool実行計画 |
| Tool Call | Toolの選定・呼び出しに関する情報 |

1つのSessionには複数のModel Interaction、Interpretation、Tool Call、Tool Resultが存在することを許容する。

### 3.4 Session内の処理ライフサイクル

```text
[ユーザーから依頼を受領]
          |
          v
[Session IDを発行]
          |
          v
[要件・目的の分析]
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
             [Confirmed Prompt]
                   |
                   v
              [Session成立]
                   |
                   v
          [ToolCallingTaskの設計]
                   |
                   v
          [実行シーケンスの確定]
                   |
                   v
             [Toolの実行]
                   |
                   v
             [開発・実装]
                   |
                   v
               [検証]
                   |
                   v
             [最終応答]
                   |
                   v
             [Session終了]
                   |
                   v
          [人間による最終評価]
```

Session成立前の対話はR00に保存する。

Session成立後のLLM通信はR02以降に保存する。

R00とR02は保存対象となる処理段階が異なる。R00の対話履歴をR02へ移動・複製することはしない。

### 3.5 ToolCallingTaskと実行シーケンス

Session成立後、OCAは確定した要件・目的に基づいてToolCallingTaskを設計する。

ToolCallingTaskと実行シーケンスは、Tool実行を開始する前に確定する。

基本設計では、確定したシーケンスをSessionの最後まで変更しない。

Session中に計画・シーケンスの変更が必要になった場合は、現在のSessionを中断し、新しいSessionとして再実行する。

Sessionを継続したまま計画やシーケンスを変更することはしない。

### 3.6 Sessionの終了状態

Sessionの状態は以下の3種類とする。

| Status | 意味 | 終端状態 |
|---|---|---|
| NormalCompleted | 計画された処理をすべて完了した | はい |
| AbnormalEnded | 処理上のエラーによって計画された処理を完了できなかった | はい |
| Interrupted | 意図的な処理中断、またはSession不成立によって処理を終了した | はい |

#### NormalCompleted

確定したToolCallingTaskおよび実行シーケンスに従い、計画された処理をすべて完了した状態。

NormalCompletedは、要求・目的を達成したことを意味しない。

成果物が要求を満たしているかどうかは、Session終了後の人間による評価で判定する。

#### AbnormalEnded

処理上のエラーによって、計画された処理を完了できなかった状態。

例：

- Tool実行基盤のリトライ上限に到達した。
- OCAまたはアプリケーションの処理上のエラーが発生した。
- その他の技術的な理由によって計画を完了できなかった。

LLM通信障害やTool実行基盤の障害などの詳細は、OCA Learning Dataではなく運用ログで管理する。

#### Interrupted

意図的な処理中断、またはSession不成立によって処理を終了した状態。

中断理由には、少なくとも以下を含める。

- ユーザーによる中断
- OCAの制御判断による中断
- 計画・実行シーケンスの変更が必要になったための中断
- 要件・目的を確定できなかったためのSession不成立

Session成立前に要件・目的を確定できずに終了した場合も、Session IDを持つ管理単位として記録し、`Interrupted`とする。

中断はSessionの失敗として扱う。

### 3.7 Sessionの状態と成果物評価の分離

Sessionの状態と、成果物の要求達成度は独立した評価軸とする。

**軸A：Sessionの処理状態**

- NormalCompleted
- AbnormalEnded
- Interrupted

**軸B：人間による成果物評価**

- 要件達成
- 部分達成
- 未達成

Sessionの処理状態は、処理がどのように終了したかを示す。

成果物評価は、Sessionによって得られた成果物が要求・目的をどの程度達成したかを示す。

両者を同一視してはならない。

例えば、NormalCompletedであっても、成果物が要件を満たしていなければ「未達成」と評価される可能性がある。

AbnormalEndedやInterruptedの場合は、評価可能な成果物が存在しないことがある。その場合、評価未実施と未達成を混同しない。

---

## 4. レコード構造

本仕様では、Sessionを中心とするRaw Dataレコードとして以下の7種類を定義する。

| ID | レコード | 主な責務 |
|---|---|---|
| R00 | Session Context | Session ID、共通メタデータ、Session成立前の対話履歴 |
| R01 | Session | Sessionの状態・開始・終了の管理 |
| R02 | Model Interaction | LLMとの入出力履歴 |
| R03 | Interpretation | OCAによる依頼の解釈結果 |
| R04 | Tool Call | Toolの選定・呼び出し情報 |
| R05 | Tool Result | 実際に実行されたToolの返却内容 |
| R06 | Evaluation | Session全体と最終成果物に対する人間の評価 |

すべてのレコードは`session_id`を保持する。

R00はSession IDと共通メタデータを管理するレコードであり、Session成立前の対話履歴も保存する。

R01〜R06は、同じSession IDを共有するレコードである。

各レコード間に親子関係は定義しない。Sessionを共通の親とする兄弟関係として扱う。

### 4.1 R00. Session Context

**責務：Sessionの識別、共通メタデータ、およびSession成立前の対話履歴を記録する。**

ユーザーから依頼を受け付けた時点で作成する。

Sessionが成立した場合も、成立しなかった場合も保存する。

Session IDおよび共通メタデータは、R00を基準として管理する。

項目候補：

| 項目 | 内容 |
|---|---|
| `session_id` | Sessionの一意なID |
| `created_at` | 依頼受付日時 |
| `schema_version` | 使用したLogical / Physical Schemaのバージョン |
| `oca_version` | OCAのバージョン |
| `collector_version` | データ収集システムのバージョン |
| `environment` | 実行環境に関する情報 |
| `initial_request` | 最初にユーザーから受け取った依頼 |
| `pre_session_interactions` | Session成立前の対話履歴 |
| `confirmed_prompt` | 確定したプロンプト。Session不成立の場合は存在しない |

`initial_request`には、ユーザーから最初に受け付けた依頼内容を保存する。
`pre_session_interactions`には、initial_requestを受け付けた後からConfirmed Promptが確定するまでに発生した追加の対話を保存する。

最初の依頼内容はinitial_requestに保存するため、pre_session_interactionsには重複して保存しない。

- OCAによる追加情報要求
- ユーザーからの追加回答
- OCAによる再分析・応答
- その他、要件・目的の確定までに発生した対話

Session成立後のModel Interactionは、この項目には含めない。Session成立後のLLM入出力はR02に保存する。

`environment`には、学習データの再現性を確認するために必要な環境情報を保持する。

具体的な項目は後続の物理Schema設計で決定する。

例：

- OS
- CPU / GPU
- 使用するLLM実行基盤
- その他、学習結果や実行結果に影響する環境情報

#### 共通メタデータの管理

Schema Version、OCA Version、Collector Version、実行環境などのメタデータは、Session中に変更されない前提とする。

これらはR00にのみ保持する。

R01〜R06には重複して保持しない。

各レコードは`session_id`によってR00の情報と対応付ける。

### 4.2 R01. Session

**責務：Sessionの処理状態およびライフサイクルを記録する。**

Session IDによって識別される処理管理単位の状態を記録する。

項目候補：

| 項目 | 内容 |
|---|---|
| `session_id` | Sessionの一意なID |
| `status` | NormalCompleted / AbnormalEnded / Interrupted |
| `started_at` | Session成立日時 |
| `completed_at` | Session終了日時 |
| `interruption_reason` | 中断理由。該当する場合のみ |

`session_id`はR00と共通のIDである。

Session成立前に処理が終了した場合も、Session管理単位は存在するため、R01を作成して状態を記録する。

Session不成立の場合は、`status`を`Interrupted`とし、`interruption_reason`に要件・目的を確定できなかった旨を記録する。

`started_at`はSessionが成立した日時を示す。Session不成立の場合は存在しない。

`completed_at`はNormalCompleted、AbnormalEnded、Interruptedのいずれの場合も、Session管理単位の終了日時を示す。

### 4.3 R02. Model Interaction

**責務：Session成立後におけるLLMとの入出力内容を記録する。**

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

`request_messages`には、そのInteractionでLLMに実際に送信したmessages全体を保存する。

Tool Callingが発生した場合も、その要求を含むAssistant Responseを保存する。

Session成立前の対話履歴はR00に保存するため、R02には含めない。

LLMとの通信障害・タイムアウトなどの運用上の情報は、OCA Learning Dataの対象外とする。

### 4.4 R03. Interpretation

**責務：Session成立後、Confirmed Promptに基づいてOCAが生成した要件・制約・タスクの構造化された解釈を記録する。**

OCAがConfirmed Promptをどのように解釈し、どのような要件・制約・タスクに分解したかを記録する。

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

本レコードにはOCA自身が生成した解釈のみを保存する。

人間が解釈・修正した内容や、正解として作成した解釈を本レコードに混在させない。

Interpretationの正確性は、個別レコードに対する評価ではなく、Session全体の最終成果物評価を通じて判断する。

### 4.5 R04. Tool Call

**責務：OCAが選定し、実行したToolの情報を記録する。**

Toolの選定と呼び出しに関する情報を保存する。

項目候補：

| 項目 | 内容 |
|---|---|
| `tool_call_record_id` | Tool Callレコードの一意なID |
| `session_id` | 所属Session |
| `interaction_id` | Tool Callを要求したInteraction |
| `sequence` | Session内でのTool実行順序 |
| `tool_name` | 選定したTool名 |
| `arguments` | Toolに渡す引数 |

`tool_call_record_id`はデータ収集システムが管理するIDである。

#### Sequenceの定義

`sequence`は、Session内におけるToolの実行順序を表す。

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

Tool実行基盤上の失敗試行は記録対象外とする。

Tool実行基盤のリトライは、成功するまで実行することを基本とする。ただし、無限ループを避けるため、実行上限を設ける。

リトライ上限に到達した場合はSessionを異常終了させる。

Tool実行基盤の失敗試行やリトライの詳細は運用ログで管理し、OCA Learning Dataには含めない。

本レコードで学習上重要なのは、確定した要件・目的に対してOCAがどのToolを選定し、どのような順序で使用したかである。

Toolの実行基盤上の成功・失敗をOCAの判断能力として評価しない。

Toolの実行が成立した後、その処理結果が要件を満たさなかった場合も、Tool単体の実行失敗とは扱わない。最終的な要求達成度はR06で評価する。

Toolの並列実行は現時点の基本設計では対象とせず、逐次実行を前提とする。

### 4.6 R05. Tool Result

**責務：実際に実行されたToolの返却内容を記録する。**

Tool Callに対応する実行結果を保存する。

項目候補：

| 項目 | 内容 |
|---|---|
| `tool_result_id` | Tool Resultの一意なID |
| `session_id` | 所属Session |
| `tool_call_record_id` | 対応するTool CallのID |
| `result` | Toolから返された内容 |
| `started_at` | 実行開始日時 |
| `completed_at` | 実行終了日時 |

Tool CallとTool Resultは原則として1対1とする。

Tool実行基盤上の失敗試行は記録対象外とする。

本レコードには、実際に実行されたToolから返された内容を保存する。

Toolの成功・失敗を示す`status`は定義しない。

Tool実行基盤上の成功・失敗は、OCAの学習対象ではない。

Toolが返した内容にテスト失敗や処理結果の不備などが含まれる場合は、その内容をそのまま保存する。

その結果が最終的に要求・目的を満たしたかどうかは、R06のSession全体に対する人間の評価で判定する。

### 4.7 R06. Evaluation

**責務：Session全体および最終成果物に対する人間の評価を記録する。**

R06は、Sessionに対する最終的な人間の評価を保存するレコードである。

個々のModel Interaction、Interpretation、Tool Call、Tool Resultを評価対象としない。

項目候補：

| 項目 | 内容 |
|---|---|
| `evaluation_id` | Evaluationの一意なID |
| `session_id` | 評価対象Session |
| `evaluation_criteria_version` | 評価基準のバージョン |
| `achievement_level` | 要件達成 / 部分達成 / 未達成 |
| `criteria_results` | 評価項目と評価結果 |
| `evaluator` | 評価者 |
| `evaluated_at` | 評価日時 |
| `comments` | 評価理由・補足 |

#### Achievement Level

人間による最終評価は、以下の3段階とする。

| 評価 | 意味 |
|---|---|
| 要件達成 | 要求された目的・要件を満たしている |
| 部分達成 | 一部の要求・要件を満たしているが、未達成の部分がある |
| 未達成 | 要求された目的・要件を満たしていない |

Sessionの状態とAchievement Levelは独立している。

NormalCompletedであっても、成果物が要求を満たしていない場合は「部分達成」または「未達成」と評価する。

AbnormalEndedやInterruptedの場合、評価可能な成果物が存在しないことがある。

評価を実施できない場合は、評価未実施として扱い、「未達成」と混同しない。

#### 評価対象の範囲

評価対象はSession全体と最終成果物に限定する。

評価では、少なくとも以下の観点を考慮できる構造とする。

- 要求・目的を正しく理解していたか。
- 必要な要件・制約を正しく抽出していたか。
- 適切なToolを選定していたか。
- Toolの選定順序・組み合わせは適切だったか。
- 実装内容は要求に適合しているか。
- 検証は適切に実施されているか。
- 最終成果物は要求された目的を達成しているか。

これらはSession全体の評価観点であり、各レコードに対する個別評価を意味しない。

同じSessionに対する複数回の評価を許容する。

評価基準の変更に対応できるよう、評価基準のバージョンを保持する。

---

## 5. レコード間の関連付け

### 5.1 基本構造

Sessionを共通の親とし、各Rレコードは同じ`session_id`を持つ。

R00とR01の間に親子関係は定義しない。

```text
                         Session
                        session_id
                            |
       +------+------+------+------+------+------+------+
       |      |      |      |      |      |      |
       v      v      v      v      v      v      v
      R00    R01    R02    R03    R04    R05    R06
    Context Session  Model  Inter- Tool   Tool  Evalu-
                   Inter- pretation Call  Result ation
                   action
```

各Rレコードは、共通の`session_id`によって同じSessionに属することを識別する。

R00はSession成立前の対話履歴を含むが、R01との親子関係や専用の関連IDは持たない。

R01〜R06も同様に、Sessionを共通の親とするレコードとして扱う。

### 5.2 関連付けの一覧

| レコード | 関連付けに使用するID | 関係 |
|---|---|---|
| R00 | `session_id` | Sessionの共通管理情報 |
| R01 | `session_id` | Sessionの状態管理 |
| R02 | `session_id` | 所属Session |
| R03 | `session_id`, `interaction_id` | 所属Session・生成元Interaction |
| R04 | `session_id`, `interaction_id` | 所属Session・要求元Interaction |
| R05 | `session_id`, `tool_call_record_id` | 所属Session・対応するTool Call |
| R06 | `session_id` | 評価対象Session |

R00とR01を関連付けるための`pre_session_id`などの専用IDは定義しない。

Session IDはすべてのRレコードで共通とする。

### 5.3 R00とR02の責務分離

R00とR02は、同じSession IDを持つが、記録対象となる処理段階が異なる。

| レコード | 記録対象 |
|---|---|
| R00 | 依頼受付から要件・目的の確定までの対話 |
| R02 | Session成立後のLLMとの入出力 |

R00に保存したSession成立前の対話をR02に複製しない。

Session成立後の通信をR00に追加しない。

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
| Dataset C | Tool引数構築 | Tool Selection → Arguments |
| Dataset D | エージェント全体 | Confirmed Prompt → Execution Trajectory / Final Result |
| Dataset E | 依頼明確化 | Ambiguous Request → Clarification Interaction / Confirmed Prompt |

同一のRaw Dataから複数種類のDatasetを生成できること。

学習目的に応じて必要なレコードだけを抽出し、Training Recordとして再構成する。

Raw Data自体は変更しない。

### 6.2 学習データの採用条件

Raw Dataが存在することや、Sessionが正常終了したことだけを理由に、学習データとして採用してはならない。

Dataset Builderは、学習用レコードの生成時に、少なくとも以下を考慮できる構造とする。

- Sessionの成立有無
- Sessionの処理状態
- Evaluationの有無
- 人間による評価結果
- 人間による学習利用の承認状態
- データ品質検証の結果
- 対象とする学習目的

Sessionが異常終了または中断した場合、そのSessionを自動的に学習用負例として採用しない。

Sessionの失敗と、成果物が要求を満たしていないことは別の概念である。

学習データとしての採用可否は、人間による評価・承認およびデータ品質の検証を経て決定する。

Session成立前の対話も、学習目的に適合し、品質が確認できる場合は採用可能とする。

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

Sessionに属するレコードは、共通の`session_id`を保持する。

レコード間の関連付けはIDによって行い、配列内の位置やファイル内の行番号だけに依存しない。

データ収集システムが発行する内部IDと、外部APIなどが発行するIDは区別する。

### 7.5 Session開始時の実行環境

Session中に学習環境・実行環境が変更されないことを前提とする。

環境情報はR00に保存し、R01〜R06には重複して保存しない。

環境変更が必要になった場合は、現在のSessionを継続せず、中断して新しいSessionとして実行する。

---

## 8. Schema Versionの管理

本書のVersion 1.4は、レコードの種類、責務、関連付けを定義する論理データモデルのバージョンである。

実際の保存形式、項目の型、必須条件などを定義する物理Schemaとは区別する。

| バージョン | 対象 | 内容 |
|---|---|---|
| Document Version | 文書 | 仕様書そのものの変更履歴 |
| Logical Schema Version | 論理構造 | レコードの種類・責務・関連付け |
| Physical Schema Version | 物理構造 | JSON/YAML定義、型、必須条件、制約 |

今回のv1.4ではLogical Schemaを更新する。

Physical Schemaは後続の設計工程で定義する。

---

## 9. 今後の設計工程

本仕様では基本的なレコードの種類と責務、関連付けを定義した。

次の工程では、以下を順番に決定する。

| ID | 設計項目 | 内容 |
|---|---|---|
| D01 | 共通項目 | 全レコードに必要な共通項目とSession IDの管理 |
| D02 | 項目の型 | String、Number、Boolean、Array、Objectなど |
| D03 | 必須・任意 | 各項目の必須条件 |
| D04 | ID仕様 | IDの生成方法と一意性 |
| D05 | 時系列・順序 | Interaction、Tool Call、Tool Resultなどの順序管理 |
| D06 | Schema定義形式 | JSONまたはYAML |
| D07 | JSONL保存構造 | レコード種別ごとの保存方法 |
| D08 | Evaluation構造 | 評価基準・評価値・学習利用承認の詳細 |
| D09 | データ検証 | 欠損・重複・不整合・破損への対応 |
| D10 | プライバシー | マスキング・削除・保存対象の制御 |
| D11 | Sessionライフサイクル | Session ID発行・成立・正常終了・異常終了・中断の管理 |
| D12 | 学習データ採用条件 | Session状態・人間の評価・データ品質に基づく採用基準 |

これらの詳細を決定した後、Schema Manager、Validator、Converter、Dataset Builderなどの実装仕様を策定する。

---

## 10. バージョン履歴

| Version | Status | Description |
|---|---|---|
| 1.0 | Superseded | 基本レコード構造、責務、関連付け、Dataset Builderの基本方針を定義 |
| 1.1 | Superseded | Interpretationの責務、Tool Sequence、Sessionの単位と関連付け、失敗データの扱い、Schema Versionの意味を明確化 |
| 1.2 | Superseded | Sessionを依頼から最終応答までの処理ライフサイクル全体として再定義。追加情報の要求・回答を同一Session内で扱う構造に変更 |
| 1.3 | Superseded | Session成立条件を要件・目的が確定したプロンプトの成立時点に変更。Session成立前の対話を独立したRaw Dataとして保存する構造を追加。Tool実行基盤上の失敗試行を記録対象から除外 |
| 1.4 | Draft | Session IDを依頼受付時点で発行し、すべてのRレコードで共通利用する構造に変更。R00をSession Contextとして再定義し、共通メタデータを集約。R00とR01の親子関係およびpre_session_idを廃止。Session状態をNormalCompleted / AbnormalEnded / Interruptedに整理。Session状態と成果物の要求達成度を独立した評価軸として定義。Toolの実行成否を学習対象から除外し、R04をTool選定・呼び出し情報、R05をTool返却内容の記録に限定。R06をSession全体と最終成果物に対する人間の評価に限定 |

**本書はOCA Learning Data Betaにおける論理データモデルの基礎仕様であり、個々のフィールドの型・必須条件・詳細な制約は後続の設計工程で確定する。**