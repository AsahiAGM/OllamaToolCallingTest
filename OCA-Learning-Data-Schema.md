# OCA Learning Data Beta
# Data Schema Specification

- **Version:** 1.5
- **Status:** Draft
- **Project:** OCA Learning Data Beta
- **Previous Version:** 1.4.1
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

Raw DataはSessionの処理中に生成・更新・上書きされる。

Session終了時にRaw Dataを確定し、その後は原則として変更しない。

Training RecordはDataset BuilderによってRaw Dataから生成する。
Training Recordの生成・変換によってRaw Dataを変更してはならない。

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

人間による評価情報は実行履歴と区別して管理する。

1つのSessionに対する最終評価は1つとする。

評価対象は、Session全体の処理によって生成された成果物一式とする。

評価では、ユーザーの要求・目的が達成されたかどうかを判定する。

個々のModel Interaction、Interpretation、Tool Callに対する
独立した最終評価は本仕様の対象外とする。

中間段階におけるユーザー評価は、起動モードに応じて取得する。

### 2.5 Sessionの失敗と学習データの区別

Sessionの正常終了・異常終了・中断は、処理ライフサイクルの状態を示す。

これらの状態だけで学習データとしての採否を決定しない。

特に、Sessionの異常終了や中断を、そのままOCAの学習用負例として扱わない。

OCAの能力を評価するための中心的な情報は、Session終了後の成果物が要求された目的・要件を達成しているかどうかである。

Learning Dataの収集有無および収集する評価情報の範囲は、
Session開始時に選択されたLearning Modeに従う。

Learning ModeがNoneの場合、Learning Dataは収集しない。
Learning ModeがResultOnlyの場合、成果物の評価のみユーザー承認を要求し、ほかの評価点は原則可とする。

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

1つのSessionには複数のModel Interaction、Interpretation、
Tool Callが存在することを許容する。

### 3.4 Session内の処理ライフサイクル

```text
[ユーザーから依頼を受領]
          |
          v
[起動モードを選択]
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
          [Tool選択・実行]
                   |
                   v
             [成果物生成]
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
            [最終成果物評価]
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

Sessionの処理計画または実行シーケンスの変更が必要になった場合、
現在のSessionをInterruptedとして終了する。

その場合、Session開始時に記録したBaseline Commitへ
Working Treeを復元し、新しいSessionとして再実行する。

### 3.6 Sessionの終了状態

Sessionの状態は以下の3種類とする。

| Status | 意味 | 終端状態 |
|---|---|---|
| NormalCompleted | 計画された処理をすべて完了した | はい |
| AbnormalEnded | 処理上のエラーによって計画された処理を完了できなかった | はい |
| Interrupted | 意図的な処理中断、またはSession不成立によって処理を終了した | はい |

#### Git Commitとの関係

- NormalCompletedの場合、Sessionの成果物をGit Commitする。
- AbnormalEndedの場合、Git CommitせずBaseline Commitへ復元する。
- Interruptedの場合、Git CommitせずBaseline Commitへ復元する。

Git復元処理の具体的な対象範囲および失敗時の処理は、
Runtime仕様で定義する。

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

**軸B：人間による最終成果物評価**

- Pass
- Fail

Sessionの処理状態は、処理がどのように終了したかを示す。

成果物評価は、Sessionによって生成された成果物が
ユーザーの要求・目的を満たしたかどうかを示す。

両者を同一視してはならない。

NormalCompletedであっても、成果物が要求を満たしていなければ
Failと評価される。

AbnormalEndedまたはInterruptedの場合も、
評価可能な成果物が存在すれば評価できる。

評価を実施していない場合は、評価レコードを生成しない。
評価未実施とFailを混同してはならない。


### 3.8 Learning Mode

OCAは起動時にLearning Modeを選択する。

Learning Modeは、Learning Dataの収集有無および
ユーザー評価を取得する範囲を決定する。

| Mode | Description |
|---|---|
| None | Learning Dataを収集しない |
| ResultOnly | 中間段階のユーザー評価を求めず、最終成果物のみ評価を取得する |
| All | 中間段階および最終成果物について、ユーザーに逐一評価を求める |

#### None

Learning Dataを収集しない。

通常のOCAとして稼働し、Learning Data用のRaw Dataレコードを生成しない。

#### ResultOnly

Sessionの実行履歴を収集する。

要件分析・定義、Tool選択、実行計画などの中間判断について、
ユーザーによる評価を求めず、すべてOKとして処理を進める。

最終成果物についてのみユーザー評価を取得する。

中間判断に対するOKは、ユーザーが実際に承認したことを意味しない。

#### All

Sessionの実行履歴を収集する。

要件分析・定義、Tool選択、実行計画などの中間段階で
ユーザーに逐一評価を求める。

ユーザーから修正要求があった場合は、
その内容を反映したうえで処理を進める。

最終成果物についてもユーザー評価を取得する。

#### Learning ModeとRaw Data

NoneではRaw Dataを生成しないため、Learning Modeを
Raw Dataに記録する必要はない。

ResultOnlyおよびAllでは、R00のlearning_modeに
選択されたモードを記録する。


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
| R05 | Evaluation | Session全体と最終成果物に対する人間の評価 |

各レコードは固有のrecord_idを持つ。

すべてのレコードは共通のsession_idを保持する。

R02およびR04は複数レコードを許容し、
共通の連結リストによってSession内の発生順序を管理する。

R00およびR01はSessionごとに1レコードとする。
R05はSessionごとに最大1レコードとする。

すべてのレコードは`session_id`を保持する。

R00はSession IDと共通メタデータを管理するレコードであり、Session成立前の対話履歴も保存する。

R01〜R05は、同じSession IDを共有するレコードである。

各レコード間に親子関係は定義しない。Sessionを共通の親とする兄弟関係として扱う。

### 4.1 R00. Session Context

**責務：Sessionの識別、共通メタデータ、およびSession成立前の対話履歴を記録する。**

ユーザーから依頼を受け付けた時点で作成する。

Sessionが成立した場合も、成立しなかった場合も保存する。

Session IDおよび共通メタデータは、R00を基準として管理する。

項目候補：

|項目	| 内容|
| --- | --- |
|record_id	|R00レコード固有ID |
|session_id	|Sessionの一意なID|
|created_at	|依頼受付・Session ID発行日時|
|logical_schema_version	|Logical Schemaのバージョン|
|physical_schema_version	|Physical Schemaのバージョン|
|learning_mode	|ResultOnly / All|
|oca_version	|OCAのバージョン|
|collector_version	|データ収集システムのバージョン|
|environment	|LLMおよびRuntimeの実行環境情報|
|initial_request	|最初にユーザーから受け取った依頼|
|pre_session_interactions	|Session成立前の対話履歴|
|confirmed_prompt	|確定したプロンプト|

`initial_request`には、ユーザーから最初に受け付けた依頼内容を保存する。
`pre_session_interactions`には、initial_requestを受け付けた後からConfirmed Promptが確定するまでに発生した追加の対話を保存する。

最初の依頼内容はinitial_requestに保存するため、pre_session_interactionsには重複して保存しない。

- OCAによる追加情報要求
- ユーザーからの追加回答
- OCAによる再分析・応答
- その他、要件・目的の確定までに発生した対話

Session成立後のModel Interactionは、この項目には含めない。Session成立後のLLM入出力はR02に保存する。

R00は依頼受付時点で作成する。

Session成立前の対話やConfirmed Promptは、
生成・確定した段階でR00へ追加・更新する。

Session中はR00を含むRaw Dataの更新・上書きを許可する。
Session終了後はRaw Dataを確定し、原則変更しない。

#### environment
`environment`には、Session中に使用するLLMおよびRuntimeの
実行環境情報をまとめて保持する。

LLMとRuntimeを別々のトップレベル項目として管理せず、
同一のenvironmentオブジェクト内に保持する。

記録対象には、少なくとも以下を含める。

- LLM Provider
- Model Name
- Model Versionまたはモデル識別情報
- Runtimeの種類・バージョン
- OS
- CPU / GPU
- その他、実行結果に影響する環境情報

Session中のLLMモデルまたはRuntime構成の変更は許可しない。

変更が必要になった場合は、現在のSessionをInterruptedとして終了し、
新しいSessionとして実行する。

#### 共通メタデータの管理

Schema Version、OCA Version、Collector Version、実行環境などのメタデータは、Session中に変更されない前提とする。

これらはR00にのみ保持する。

R01〜R05には重複して保持しない。

各レコードは`session_id`によってR00の情報と対応付ける。

### 4.2 R01. Session

**責務：Sessionの処理状態およびライフサイクルを記録する。**

Session IDによって識別される処理管理単位の状態を記録する。

項目候補：

| 項目 | 内容 |
|---|---|
|record_id	|R01レコード固有ID |
|session_id	|Sessionの一意なID |
|status	|NormalCompleted / AbnormalEnded / Interrupted|
|started_at	|Session成立日時|
|completed_at	|Session管理単位の終了日時|
|interruption_reason	|中断理由|
|baseline_commit_sha	|Session開始時のBaseline Commit SHA|
|final_commit_sha	|NormalCompleted時の最終Commit SHA|

`session_id`はR00と共通のIDである。

Session成立前に処理が終了した場合も、Session管理単位は存在するため、R01を作成して状態を記録する。

Session不成立の場合は、`status`を`Interrupted`とし、`interruption_reason`に要件・目的を確定できなかった旨を記録する。

`started_at`はSessionが成立した日時を示す。Session不成立の場合は存在しない。

`completed_at`はNormalCompleted、AbnormalEnded、Interruptedのいずれの場合も、Session管理単位の終了日時を示す。

R01はSession ID発行後に作成し、Sessionの処理状態が確定するまで
必要な情報を更新する。

Sessionが成立していない場合、started_atはNULLとする。

Sessionが終了するまではcompleted_atをNULLとする。

NormalCompletedの場合は、成果物のGit Commitを実施し、
そのCommit SHAをfinal_commit_shaに記録する。

AbnormalEndedまたはInterruptedの場合はGit Commitを実施せず、
final_commit_shaはNULLとする。

### 4.3 R02. Model Interaction

**責務：Session成立後におけるLLMとの入出力内容を記録する。**

Ollama APIなどを通じてLLMを1回呼び出すごとに1レコードを作成する。

PromptとAssistant Responseは同一レコードにまとめる。ただし、入力と出力は別フィールドとして保持する。

項目候補：

| 項目 | 内容 |
|---|---|
|`record_id`|R02レコード固有ID |
| `session_id` | 所属Session |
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
|`record_id`	|R03レコード固有ID|
| `session_id` | 所属Session |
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
|`record_id`	|R04レコード固有ID|
| `session_id` | 所属Session |
|`previous_record_id`	|直前のR02またはR04レコードのID|
| `tool_name` | 選定したTool名 |
| `arguments` | Toolに渡す引数 |

`tool_call_record_id`はデータ収集システムが管理するIDである。

#### Sequenceの定義

R02およびR04は共通の連結リストによって、
Session内での発生順序を管理する。

各レコードはrecord_idを持ち、
previous_record_idには直前のR02またはR04レコードのrecord_idを設定する。

Session内の最初のR02またはR04レコードでは、
previous_record_idをNULLとする。

これにより、LLMとのInteractionとTool Callを
単一の時系列として復元できる。

R02とR04の間に、別途Interaction IDなどの関連付けは設けない。

例）
```text
R02-001 (previous_record_id = NULL)
    |
    v
R04-001 (previous_record_id = R02-001)
    |
    v
R04-002 (previous_record_id = R04-001)
    |
    v
R02-002 (previous_record_id = R04-002)
    |
    v
R04-003 (previous_record_id = R02-002)

```
### 4.6 R05. Evaluation

**責務：Session全体および最終成果物に対する人間の評価を記録する。**

R05は、Sessionに対する最終的な人間の評価を保存するレコードである。

個々のModel Interaction、Interpretation、Tool Call、Tool Resultを評価対象としない。

項目候補：

| 項目 | 内容 |
|---|---|
|`record_id`	|R05レコード固有ID|
|`session_id`	|評価対象Session|
|`result`	|Pass / Fail|
| `evaluated_at` | 評価日時 |
| `comments` | 評価理由・補足 |

#### Evaluation Result

人間による最終評価は、以下の2種類とする。

| 評価 | 意味 |
|---|---|
| Pass | ユーザーの要求・目的を満たした |
| Fail | ユーザーの要求・目的を満たさなかった |

評価対象はSession全体の成果物一式とする。

成果物、テスト結果、要求・要件の達成状況を踏まえて、
最終的にユーザーの要求・目的を満たしたかどうかを判定する。

Sessionの処理状態と評価結果は独立している。

NormalCompletedであっても、要求を満たさなければFailとなる。

評価未実施の場合はR05を生成しない。
評価未実施とFailを混同してはならない。

1つのSessionに対してR05は最大1レコードとする。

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
       +------+------+------+------+------+------+
       |      |      |      |      |      |
       v      v      v      v      v      v
      R00    R01    R02    R03    R04    R05
    Context Session  Model  Inter- Tool  Evalu-
                   Inter- pretation Call  ation
                   action
                         |
                   R02 / R04
                   共通連結リスト
```

R00、R01、R02、R03、R04、R05は
session_idによって同一Sessionに所属する。

R02およびR04はprevious_record_idによって
共通の連結リストを構成する。

R03およびR05はsession_id以外の
他レコードへの関連IDを持たない。

各Rレコードは、共通の`session_id`によって同じSessionに属することを識別する。

R00はSession成立前の対話履歴を含むが、R01との親子関係や専用の関連IDは持たない。

R01〜R05も同様に、Sessionを共通の親とするレコードとして扱う。

### 5.2 関連付けの一覧

| レコード | 関連付けに使用するID | 関係 |
|---|---|---|
| R00 | `session_id` | Sessionの共通管理情報 |
| R01 | `session_id` | Sessionの状態管理 |
| R02 | `session_id`,`previous_record_id` | 所属Session・共通Sequence |
| R03 | `session_id`| 所属Session |
| R04 | `session_id`, `previous_record_id` | 所属Session・共通Sequence |
| R05 | `session_id` | 評価対象Session |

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
| Dataset D | エージェント全体 |Confirmed Prompt → Model Interaction / Tool Call / Final Deliverable |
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
- データ品質検証の結果
- 対象とする学習目的

Sessionが異常終了または中断した場合、そのSessionを自動的に学習用負例として採用しない。

Sessionの失敗と、成果物が要求を満たしていないことは別の概念である。

学習データとしての採用可否は、人間による評価・承認およびデータ品質の検証を経て決定する。

Session成立前の対話も、学習目的に適合し、品質が確認できる場合は採用可能とする。

#### LearnMode

Learning Dataの収集対象はSession開始時に選択された
Learning Modeに従う。

Noneの場合、Learning Dataは生成しない。

ResultOnlyの場合、最終成果物に対する評価を収集する。

Allの場合、中間段階のユーザー評価および最終成果物に対する評価を
収集対象とする。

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

各Raw Dataレコードは一意なrecord_idを持つ。

すべてのレコードは共通のsession_idを保持する。

R02およびR04は、previous_record_idによって
Session内の発生順序を復元する。

R02およびR04以外のレコード間に、
不要な関連IDを設けない。

レコード間の関連付けはIDによって行い、
配列内の位置やファイル内の行番号だけに依存しない。

データ収集システムが発行する内部IDと、
外部APIなどが発行するIDは区別する。

### 7.5 Session開始時の実行環境

Session中に学習環境・実行環境が変更されないことを前提とする。

環境情報はR00に保存し、R01〜R05には重複して保存しない。

環境変更が必要になった場合は、現在のSessionを継続せず、中断して新しいSessionとして実行する。

---

## 8. Schema Versionの管理

本書のVersionは、文書およびLogical Schemaの変更履歴を示す。

Logical Schemaは、レコードの種類・責務・関連付けを定義する。

Physical Schemaは、実際の保存形式、項目の型、必須条件、
制約などを定義する。

Logical Schema VersionとPhysical Schema Versionは
独立して管理する。

---

## 9. 今後の設計工程

本仕様では基本的なレコードの種類と責務、関連付けを定義した。

次の工程では、以下を順番に決定する。

| ID | 設計項目 | 内容 |
|---|---|---|
D01	共通項目	変更なし
D02	項目の型	変更なし
D03	必須・任意	変更なし
D04	ID仕様	変更なし
D05	時系列・順序	InteractionとTool Callの共通連結リストを対象とする
D05	Schema定義形式	変更なし
D07	JSONL保存構造	変更なし
D08	Evaluation構造	最終評価と中間評価の構造を区別する
D09	データ検証	変更なし
D10	プライバシー	変更なし
D11	Sessionライフサイクル	Learning ModeとGit Baseline・復元処理を含める
D12	学習データ採用条件	Learning Mode別の収集対象を考慮する

これらの詳細を決定した後、Schema Manager、Validator、Converter、Dataset Builderなどの実装仕様を策定する。

---

## 10. バージョン履歴

| Version | Status | Description |
|---|---|---|
| 1.0 | Superseded | 基本レコード構造、責務、関連付け、Dataset Builderの基本方針を定義 |
| 1.1 | Superseded | Interpretationの責務、Tool Sequence、Sessionの単位と関連付け、失敗データの扱い、Schema Versionの意味を明確化 |
| 1.2 | Superseded | Sessionを依頼から最終応答までの処理ライフサイクル全体として再定義。追加情報の要求・回答を同一Session内で扱う構造に変更 |
| 1.3 | Superseded | Session成立条件を要件・目的が確定したプロンプトの成立時点に変更。Session成立前の対話を独立したRaw Dataとして保存する構造を追加。Tool実行基盤上の失敗試行を記録対象から除外 |
| 1.4 | Draft | Session IDを依頼受付時点で発行し、すべてのRレコードで共通利用する構造に変更。R00をSession Contextとして再定義し、共通メタデータを集約。R00とR01の親子関係およびpre_session_idを廃止。Session状態をNormalCompleted / AbnormalEnded / Interruptedに整理。Session状態と成果物の要求達成度を独立した評価軸として定義。Toolの実行成否を学習対象から除外し、R04をTool選定・呼び出し情報、R05をTool返却内容の記録に限定。R05をSession全体と最終成果物に対する人間の評価に限定 |
| 1.5 | Draft |LLMおよびRuntime環境情報の統合、Session中のRaw Data更新と終了後の確定、R02・R04共通Sequence、レコード固有IDと複数レコード対応、R05 Tool Resultの削除、R05の二値最終評価と単一評価制約、Learning Mode（None / ResultOnly / All）の追加、Git Baseline Commitおよび異常終了・中断時の復元方針を定義|

**本書はOCA Learning Data Betaにおける論理データモデルの基礎仕様であり、個々のフィールドの型・必須条件・詳細な制約は後続の設計工程で確定する。**