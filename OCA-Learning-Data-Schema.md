# OCA Learning Data Beta

# Data Schema Specification

-   **Document Version:** 1.5.1
-   **Logical Schema Version:** 1.5.1
-   **Physical Schema Version:** TBD
-   **Status:** Draft
-   **Project:** OCA Learning Data Beta
-   **Previous Version:** 1.5
-   **Purpose:**
    OCAの実行過程と成果物を構造化して記録し、人間による評価・検証を通じて、将来の教師あり学習およびモデル品質改善に再利用可能なデータセットを継続的に構築する。

------------------------------------------------------------------------

## 1. 目的

本仕様は、OCA（Ollama Coding
Agent）の実行過程、LLMが生成した応答、Toolの選択情報、成果物および人間による評価を収集・保存するための論理データモデルを定義する。

収集したRaw Dataは、人間による評価・検証を経て、将来的なSFT（Supervised
Fine-Tuning）やLoRAなどの学習に利用する。

本仕様ではRaw Dataと学習用データセットを分離し、同じRaw
Dataから異なる学習目的に応じたTraining Datasetを生成できる構造とする。

Sessionの成立・不成立、正常終了・異常終了・中断は、データの保存可否とは別に管理する。ただし、Learning
ModeがNoneの場合はRaw Dataを収集しない。

Sessionの失敗や中断を自動的に学習用負例として扱ってはならない。

## 2. 基本設計方針

### 2.1 Raw DataとTraining Datasetの分離

以下の3種類を区別する。

  ----------------------------------------------------------------------------------------------------------------------
  データ                              役割
  ----------------------------------- ----------------------------------------------------------------------------------
  Raw Data                            OCAの処理過程、LLM生成応答、Tool選択、関連する対話および評価を記録する原本データ

  Training Record                     特定の学習目的に合わせてRaw Dataから生成するレコード

  Training Dataset                    学習対象として選別・検証されたTraining Recordの集合
  ----------------------------------------------------------------------------------------------------------------------

Raw DataはSessionの処理中に生成・更新・上書きされる。

Session終了時にRaw Dataを確定し、その後は原則として変更しない。

Training RecordはDataset BuilderによってRaw Dataから生成する。Training
Recordの生成・変換によってRaw Dataを変更してはならない。

### 2.2 Sessionを中心としたレコード管理

Sessionはデータ管理上の共通単位である。

Session
IDはユーザーから依頼を受け付けた時点で発行する。要件・目的が確定してSessionが成立するかどうかは、その後の処理によって決まる。

したがって、Sessionの成立前後にかかわらず、同一のSession IDを使用する。

すべてのRaw
Dataレコードは`session_id`を保持し、どのSessionに属するデータなのかを識別できるようにする。

各RレコードはSessionを共通の親とする子レコードであり、R00とR01のようなレコード間に親子関係を定義しない。レコード間の参照が必要な場合は、各レコードが持つ個別IDを利用する。

### 2.3 拡張性

収集項目・評価項目・学習関連パラメータは、データ収集期間中に追加できる設計とする。

既存項目の意味は変更しない。意味が異なる項目が必要になった場合は、新しい項目として追加する。

項目の非採用は許容するが、Raw
Dataから物理削除しないことを原則とする。ただし、保持禁止情報や誤って保存された情報など、削除が必要な場合はこの原則の例外とする。

過去データの意味が、後から追加された項目によって変わらないようにする。

### 2.4 評価データの独立性

人間による評価情報は、OCAの生成・実行履歴と区別して管理する。

1つのSessionに対する最終評価は最大1つとする。評価対象は、Session全体の処理によって生成された成果物一式である。

最終評価では、ユーザーの要求・目的が達成されたかどうかを判定する。

中間段階におけるユーザー評価は、Learning
Modeに応じて取得し、評価対象となったR01〜R04の該当レコードに保持する。中間評価とSession全体の最終評価は別の概念である。

### 2.5 Sessionの失敗と学習データの区別

Sessionの正常終了・異常終了・中断は、処理ライフサイクルの状態を示す。これらの状態だけで学習データとしての採否を決定しない。

特に、Sessionの異常終了や中断を、そのままOCAの学習用負例として扱わない。

OCAの能力を評価するための中心的な情報は、Session終了後の成果物が要求された目的・要件を達成しているかどうかである。

Learning
Dataの収集有無および収集する評価情報の範囲は、Session開始時に選択されたLearning
Modeに従う。

-   `None`：Learning Dataを収集しない。
-   `ResultOnly`：中間評価をユーザーに求めず、最終成果物の評価のみ取得する。中間評価フィールドはNULLとする。
-   `All`：中間段階および最終成果物について、ユーザーに評価を求める。

ResultOnlyにおいて処理を継続することは、中間判断をユーザーが承認したことを意味しない。

### 2.6 Session成立前データの保持

Session成立前の依頼明確化・追加情報取得の過程も、Learning
ModeがNone以外の場合はRaw Dataとして保存する。

要件・目的を確定できずSessionが成立しなかった場合も、Session
IDを持つ管理単位として記録する。

Sessionの成立有無によってSession IDや共通メタデータの扱いを変更しない。

Session成立前のユーザー入力・OCA応答はR00に保存する。Session成立後にLLMが生成した応答はR02に保存する。

## 3. Sessionの定義

**Sessionとは、ユーザーからの1つの依頼に対して発行される一連の処理管理単位であり、要件・目的の明確化から、ToolCallingTaskの設計、開発・検証処理、最終応答までを管理する単位である。**

Session
IDは依頼受付時点で発行する。ただし、Sessionとして処理を開始するためには、要件・目的が確定していなければならない。

要件・目的を確定できなかった場合は、Session不成立として扱う。

### 3.1 Session IDの発行と成立

Session IDの発行とSessionの成立は異なる。

  ------------------------------------------------------------------------------------------------------
  概念                                意味
  ----------------------------------- ------------------------------------------------------------------
  Session IDの発行                    ユーザーから依頼を受け付け、その依頼を管理するIDを割り当てること

  Session成立                         要件・目的が確定し、ToolCallingTaskを設計できる状態になること

  Session終了                         正常終了・異常終了・中断のいずれかによって処理を終えること
  ------------------------------------------------------------------------------------------------------

Session
IDは依頼受付時点で発行するため、Session不成立の場合もIDは存在する。

Session成立前の対話とSession成立後の処理は、同一のSession IDで管理する。

### 3.2 Session成立条件

Sessionが成立するためには、少なくとも以下が確定している必要がある。

-   ユーザーの要求
-   達成すべき目的
-   ToolCallingTaskを設計するために必要な情報

これらが確定したプロンプトをSessionの開始入力とする。

要件・目的が不明確な場合は、追加情報を要求して明確化を試みる。必要な情報を確定できないまま処理を終了した場合、Sessionは不成立とする。

### 3.3 SessionとPromptの違い

  ----------------------------------------------------------------------------------------------
  用語                                定義
  ----------------------------------- ----------------------------------------------------------
  Session                             1つの依頼に対する処理管理単位

  Prompt                              LLMに送信する入力

  Confirmed Prompt                    Sessionを成立させるための要件・目的が確定したプロンプト

  ToolCalling Task                    確定した要求・目的を達成するために設計されたTool実行計画

  Tool Call                           Toolの選定・呼び出しに関する情報

  Model Response                      Session成立後にLLMが生成した応答内容
  ----------------------------------------------------------------------------------------------

Confirmed
PromptはR00のSessionメタデータとして保存する。Session成立後にLLMへ送信する各リクエストの全文、messages、Tool定義、モデルパラメータ等はLearning
Dataに保存しない。

### 3.4 Session内の処理ライフサイクル

``` text
[ユーザーから依頼を受領]
          |
          v
[Learning Modeを選択]
          |
          v
[Session IDを発行]
          |
          v
[Git Baselineを確定]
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
              [Tool選択]
                   |
                   v
              [Tool実行]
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

Session成立前の対話はR00に保存する。Session成立後にLLMが生成した応答はR02に保存する。

### 3.5 ToolCallingTaskと実行シーケンス

Tool選択はSession成立後に行う。

Session成立後、OCAは確定した要件・目的に基づいてToolCallingTaskを設計し、Tool実行前に実行シーケンスを確定する。

確定したシーケンスは、基本設計ではSessionの最後まで変更しない。

Session中にTool選択または実行計画の修正が必要になった場合は、現在のSessionをInterruptedとして終了する。修正後の計画は新しいSessionで実行する。Sessionを継続したまま計画やシーケンスを変更してはならない。

Interruptedの場合は、Session開始時に記録したBaseline CommitへWorking
Treeを復元する。

### 3.6 Sessionの終了状態

Sessionの状態は以下の3種類とする。

  -------------------------------------------------------------------------------------------------------------
  Status                  意味                                                          終端状態
  ----------------------- ------------------------------------------------------------- -----------------------
  NormalCompleted         計画された処理をすべて完了した                                はい

  AbnormalEnded           処理上のエラーによって計画された処理を完了できなかった        はい

  Interrupted             意図的な処理中断、またはSession不成立によって処理を終了した   はい
  -------------------------------------------------------------------------------------------------------------

#### Git Commitおよび復元との関係

-   `NormalCompleted`の場合、Sessionの成果物をGit
    Commitし、そのSHAを記録する。
-   `AbnormalEnded`の場合、Git CommitせずBaseline Commitへ復元する。
-   `Interrupted`の場合、Git CommitせずBaseline Commitへ復元する。
-   Session不成立の場合もInterruptedとして扱い、Baseline
    Commitへ復元する。

したがって、NormalCompleted以外のすべての終了状態でBaseline
Commitへの復元を行う。

復元対象の詳細（tracked/untracked/ignored files等）、Working
Treeの事前条件、復元失敗時の処理はRuntime仕様で定義する。本仕様は復元コマンドや実装手順を規定しない。

#### NormalCompleted

確定したToolCallingTaskおよび実行シーケンスに従い、計画された処理をすべて完了した状態。

NormalCompletedは、要求・目的を達成したことを意味しない。成果物が要求を満たしているかどうかは、Session終了後の人間による評価で判定する。

#### AbnormalEnded

処理上のエラーによって、計画された処理を完了できなかった状態。

例：

-   Tool実行基盤のリトライ上限に到達した。
-   OCAまたはアプリケーションの処理上のエラーが発生した。
-   その他の技術的な理由によって計画を完了できなかった。

LLM通信障害やTool実行基盤の障害などの運用上の詳細は、OCA Learning
Dataではなく運用ログで管理する。Learning
Dataには運用障害の生ログを保存しない。

#### Interrupted

意図的な処理中断、またはSession不成立によって処理を終了した状態。

中断理由には、少なくとも以下を含める。

-   ユーザーによる中断
-   OCAの制御判断による中断
-   Tool選択・実行計画の変更が必要になったための中断
-   要件・目的を確定できなかったためのSession不成立

Session成立前に要件・目的を確定できずに終了した場合も、Session
IDを持つ管理単位として記録し、`Interrupted`とする。

### 3.7 Sessionの状態と成果物評価の分離

Sessionの状態と、成果物の要求達成度は独立した評価軸とする。

**軸A：Sessionの処理状態**

-   NormalCompleted
-   AbnormalEnded
-   Interrupted

**軸B：人間による最終成果物評価**

-   Pass
-   Fail

Sessionの処理状態は、処理がどのように終了したかを示す。成果物評価は、Sessionによって生成された成果物がユーザーの要求・目的を満たしたかどうかを示す。両者を同一視してはならない。

NormalCompletedであっても、成果物が要求を満たしていなければFailと評価される。

AbnormalEndedまたはInterruptedの場合も、評価可能な成果物が存在すれば評価できる。

評価を実施していない場合はR05を生成しない。評価未実施とFailを混同してはならない。

### 3.8 Learning Mode

OCAは起動時にLearning Modeを選択する。Learning ModeはLearning
Dataの収集有無およびユーザー評価を取得する範囲を決定する。

  --------------------------------------------------------------------------------------------------
  Mode                                Description
  ----------------------------------- --------------------------------------------------------------
  None                                Learning Dataを収集しない

  ResultOnly                          中間段階のユーザー評価を求めず、最終成果物のみ評価を取得する

  All                                 中間段階および最終成果物について、ユーザーに逐一評価を求める
  --------------------------------------------------------------------------------------------------

#### None

Learning Dataを収集しない。通常のOCAとして稼働し、Learning Data用のRaw
Dataレコードを生成しない。

#### ResultOnly

Sessionの実行履歴を収集する。

要件分析・定義、Interpretation、Tool選択、実行計画などの中間判断について、ユーザーによる評価を求めない。中間評価フィールドはNULLとする。処理を継続することは、ユーザーが実際に承認したことを意味しない。

最終成果物についてのみユーザー評価を取得する。

#### All

Sessionの実行履歴を収集する。

要件分析・定義、Interpretation、Tool選択、実行計画などの中間段階でユーザーに評価を求める。評価結果は対応するR01〜R04レコードの中間評価フィールドに保存する。評価がまだ行われていない場合はNULLとする。

ユーザーから修正要求があった場合は、その内容を反映する。修正によってTool選択または実行計画の変更が必要となる場合は、3.5に従って現在のSessionをInterruptedとして終了し、新しいSessionで実行する。

最終成果物についてもユーザー評価を取得し、R05に保存する。

#### Learning ModeとRaw Data

NoneではRaw Dataを生成しないため、Learning Modeを含むLearning
Data用メタデータも保存しない。

ResultOnlyおよびAllでは、R00の`learning_mode`に選択されたモードを記録する。

## 4. レコード構造

本仕様では、Sessionを中心とするRaw
Dataレコードとして以下の6種類を定義する。

  ----------------------------------------------------------------------------------------------------
  ID                      レコード                主な責務
  ----------------------- ----------------------- ----------------------------------------------------
  R00                     Session Context         Session
                                                  ID、共通メタデータ、Session成立前の対話、Confirmed
                                                  Prompt

  R01                     Session                 Sessionの状態・開始・終了・Git情報

  R02                     Model Response          Session成立後にLLMが生成したすべての応答内容

  R03                     Interpretation          OCAによる依頼の解釈結果

  R04                     Tool Call               OCAが選定したToolと引数

  R05                     Evaluation              Session全体と最終成果物に対する人間の評価
  ----------------------------------------------------------------------------------------------------

各レコードは固有の`record_id`を持つ。すべてのレコードは共通の`session_id`を保持する。

R00およびR01はSessionごとに1レコードとする。R02、R03、R04は複数レコードを許容する。R05はSessionごとに最大1レコードとする。

R00はSession成立前の対話履歴と共通メタデータを管理する。R01〜R05は同じSession
IDを共有するレコードである。

各レコード間に親子関係は定義しない。Sessionを共通の親とする兄弟関係として扱う。

### 4.1 R00. Session Context

**責務：Sessionの識別、共通メタデータ、Session成立前の対話履歴、および確定した入力プロンプトを記録する。**

ユーザーから依頼を受け付けた時点で作成する。Sessionが成立した場合も、成立しなかった場合も、Learning
ModeがNone以外であれば保存する。

項目候補：

  項目                         内容
  ---------------------------- -----------------------------------
  `record_id`                  R00レコード固有ID
  `session_id`                 Sessionの一意なID
  `created_at`                 依頼受付・Session ID発行日時
  `logical_schema_version`     Logical Schemaのバージョン
  `physical_schema_version`    Physical Schemaのバージョン
  `learning_mode`              ResultOnly / All
  `oca_version`                OCAのバージョン
  `collector_version`          データ収集システムのバージョン
  `environment`                LLMおよびRuntimeの実行環境情報
  `initial_request`            最初にユーザーから受け取った依頼
  `pre_session_interactions`   Session成立前の対話履歴
  `confirmed_prompt`           Session成立時に確定したプロンプト

`initial_request`には、ユーザーから最初に受け付けた依頼内容を保存する。

`pre_session_interactions`には、initial_requestを受け付けた後からConfirmed
Promptが確定するまでに発生した追加の対話を保存する。例えば、OCAによる追加情報要求、ユーザーからの追加回答、OCAによる再分析・応答などを含む。initial_requestの内容を重複して保存しない。

`confirmed_prompt`にはSession成立時に確定した入力プロンプトを保存する。これはSessionの入力条件を示すメタデータであり、Session成立後に行われる各LLM呼び出しのrequest_messagesや通信ログを意味しない。

Session成立後にLLMが生成した応答はR02に保存する。R00にSession成立後のLLM応答を追加しない。

R00は依頼受付時点で作成する。Session成立前の対話やConfirmed
Promptは、生成・確定した段階でR00へ追加・更新する。Session終了後はRaw
Dataを確定し、原則変更しない。

#### environment

`environment`には、Session中に使用するLLMおよびRuntimeの実行環境情報をまとめて保持する。

LLMとRuntimeを別々のトップレベル項目として管理せず、同一の`environment`オブジェクト内に保持する。

記録対象には、少なくとも以下を含める。

-   LLM Provider
-   Model Name
-   Model Versionまたはモデル識別情報
-   Runtimeの種類・バージョン
-   OS
-   CPU / GPU
-   その他、実行結果に影響する環境情報

Session中のLLMモデルまたはRuntime構成の変更は許可しない。変更が必要になった場合は、現在のSessionをInterruptedとして終了し、新しいSessionとして実行する。

#### 共通メタデータの管理

Schema Version、OCA Version、Collector
Version、実行環境などの共通メタデータはR00にのみ保持する。R01〜R05には重複して保持しない。

### 4.2 R01. Session

**責務：Sessionの処理状態、ライフサイクル、およびGit
Baseline/Commit情報を記録する。**

項目候補：

  ---------------------------------------------------------------------------
  項目                                内容
  ----------------------------------- ---------------------------------------
  `record_id`                         R01レコード固有ID

  `session_id`                        Sessionの一意なID

  `status`                            NormalCompleted / AbnormalEnded /
                                      Interrupted

  `started_at`                        Session成立日時

  `completed_at`                      Session管理単位の終了日時

  `interruption_reason`               中断理由

  `baseline_commit_sha`               Session ID発行時に確定したBaseline
                                      Commit SHA

  `final_commit_sha`                  NormalCompleted時の最終Commit SHA

  `intermediate_evaluation`           R01に対する中間評価。未評価の場合NULL
  ---------------------------------------------------------------------------

`session_id`はR00と共通のIDである。

Session成立前に処理が終了した場合も、Session管理単位は存在するため、R01を作成して状態を記録する。

Session不成立の場合は`status`を`Interrupted`とし、`interruption_reason`に要件・目的を確定できなかった旨を記録する。`started_at`はNULLとする。

`started_at`はSessionが成立した日時を示す。`completed_at`はNormalCompleted、AbnormalEnded、Interruptedのいずれの場合も、Session管理単位の終了日時を示す。

R01はSession
ID発行後に作成し、Sessionの処理状態が確定するまで必要な情報を更新する。

Sessionが終了するまでは`completed_at`をNULLとする。

NormalCompletedの場合は成果物のGit Commitを実施し、そのCommit
SHAを`final_commit_sha`に記録する。

AbnormalEndedまたはInterruptedの場合はGit Commitを実施せず、Baseline
Commitへ復元する。`final_commit_sha`はNULLとする。

`baseline_commit_sha`はSession ID発行時点のGit
HEADを記録する。Session不成立を含むすべての異常終了・中断で復元できるよう、Baselineの確定はSession成立より前に行う。

#### intermediate_evaluation

`intermediate_evaluation`は、R01のSession状態・ライフサイクルに関する中間評価を保持する。

-   Allでユーザーが評価した場合は、その評価結果を保存する。
-   ResultOnlyでは評価を求めず、NULLとする。
-   まだ評価されていない場合はNULLとする。

NULLは未評価を意味し、Passやユーザー承認を意味しない。

### 4.3 R02. Model Response

**責務：Session成立後にLLMが生成した応答内容を記録する。**

LLM呼び出しに対してLLMが応答を生成するたびに1レコードを作成する。Tool
Calling要求を含む応答、通常のテキスト応答、最終応答など、Session成立後にLLMが生成したすべての応答内容を対象とする。

R02はLLMが生成した出力を保存するレコードであり、LLMとの通信ログ全体を保存するものではない。

項目候補：

  項目                        内容
  --------------------------- --------------------------------------------------
  `record_id`                 R02レコード固有ID
  `session_id`                所属Session
  `previous_record_id`        直前のR02 / R03 / R04レコードのID
  `response_content`          LLMが生成した応答内容
  `response_type`             応答の種別。例：text / tool_call_request / mixed
  `created_at`                応答生成日時
  `intermediate_evaluation`   R02に対する中間評価。未評価の場合NULL

`response_content`には、LLMが生成した応答の内容を保存する。Tool
Calling要求を含む場合は、その要求内容も対象とする。Tool
Calling要求に含まれるTool名や引数は、R04にも構造化して保存する。

R02にLLMへの入力内容を複製しない。LLMへの入力プロンプトはR00のConfirmed
PromptがSessionの起点となる入力情報であり、Session成立後の個々のLLMリクエスト全文はLearning
Dataの保存対象外とする。

以下は保存対象外とする。

-   LLMに送信したrequest_messages全体
-   システムプロンプトや各呼び出しの入力messages
-   Tool定義全文
-   temperature、context length等のモデルパラメータ
-   Tool実行結果（Tool Result）
-   通信障害、タイムアウト等の運用ログ

R02は1
Sessionに複数存在する。各レコードの`record_id`は固有であり、R03/R04と共通の時系列リンクを構成する。

#### intermediate_evaluation

R02に対する中間評価を保持する。

-   Allでユーザーが評価した場合は、その評価結果を保存する。
-   ResultOnlyでは評価を求めず、NULLとする。
-   まだ評価されていない場合はNULLとする。

NULLは未評価を意味し、Passやユーザー承認を意味しない。

### 4.4 R03. Interpretation

**責務：Session成立後、Confirmed
Promptに基づいてOCAが生成した要件・制約・タスクの構造化された解釈を記録する。**

OCAがConfirmed
Promptをどのように解釈し、どのような要件・制約・タスクに分解したかを記録する。

項目候補：

  項目                          内容
  ----------------------------- ---------------------------------------
  `record_id`                   R03レコード固有ID
  `session_id`                  所属Session
  `previous_record_id`          直前のR02 / R03 / R04レコードのID
  `source_response_record_id`   解釈の根拠となったR02レコードID
  `requirements`                抽出した要件
  `constraints`                 制約条件
  `tasks`                       分解したタスク
  `assumptions`                 OCAが置いた仮定
  `ambiguities`                 解釈できなかった点
  `created_at`                  作成日時
  `intermediate_evaluation`     R03に対する中間評価。未評価の場合NULL

Interpretationは1つのSessionに複数存在することを許容する。過去の解釈を上書きせず、新しい解釈を別レコードとして保存する。

本レコードにはOCA自身が生成した解釈のみを保存する。人間が修正した内容や正解として作成した解釈を混在させない。

`source_response_record_id`は、解釈の根拠となったR02を参照する。対応するR02が存在しない場合はNULLを許容する。

Interpretationの正確性は中間評価およびSession全体の最終成果物評価を通じて判断する。

#### intermediate_evaluation

R03に対する中間評価を保持する。

-   Allでユーザーが評価した場合は、その評価結果を保存する。
-   ResultOnlyでは評価を求めず、NULLとする。
-   まだ評価されていない場合はNULLとする。

NULLは未評価を意味し、Passやユーザー承認を意味しない。

### 4.5 R04. Tool Call

**責務：OCAが選定したToolと、そのToolに渡す引数を記録する。**

Toolの選定・呼び出し要求に関する情報を保存する。Tool実行基盤の内部的な試行やTool
Resultは保存対象外とする。

項目候補：

  項目                          内容
  ----------------------------- ---------------------------------------
  `record_id`                   R04レコード固有ID
  `session_id`                  所属Session
  `previous_record_id`          直前のR02 / R03 / R04レコードのID
  `source_response_record_id`   Tool Calling要求を含むR02レコードID
  `tool_name`                   選定したTool名
  `arguments`                   Toolに渡す引数
  `created_at`                  Tool Call生成日時
  `intermediate_evaluation`     R04に対する中間評価。未評価の場合NULL

`record_id`をR04レコードの固有IDとして使用する。`tool_call_record_id`などの別IDは設けない。

R04が記録するのは、OCAが選定したToolおよび引数である。Toolの実行成功・失敗や返却内容を記録するものではない。

`source_response_record_id`はTool
Calling要求を含むR02レコードを参照する。参照先が存在しない場合はNULLを許容する。

#### intermediate_evaluation

R04に対する中間評価を保持する。

-   Allでユーザーが評価した場合は、その評価結果を保存する。
-   ResultOnlyでは評価を求めず、NULLとする。
-   まだ評価されていない場合はNULLとする。

NULLは未評価を意味し、Passやユーザー承認を意味しない。

### 4.6 R05. Evaluation

**責務：Session全体および最終成果物に対する人間の最終評価を記録する。**

R05はSessionに対する最終的な人間の評価を保存するレコードである。個々のModel
Response、Interpretation、Tool Call、Tool Resultを最終評価対象としない。

項目候補：

  項目                            内容
  ------------------------------- ----------------------
  `record_id`                     R05レコード固有ID
  `session_id`                    評価対象Session
  `result`                        Pass / Fail
  `evaluation_criteria_version`   評価基準のバージョン
  `evaluated_at`                  評価日時
  `comments`                      評価理由・補足

#### Evaluation Result

人間による最終評価は以下の2種類とする。

  評価   意味
  ------ --------------------------------------
  Pass   ユーザーの要求・目的を満たした
  Fail   ユーザーの要求・目的を満たさなかった

評価対象はSession全体の成果物一式とする。成果物、テスト結果、要求・要件の達成状況を踏まえて、最終的にユーザーの要求・目的を満たしたかどうかを判定する。

Sessionの処理状態と評価結果は独立している。NormalCompletedであっても、要求を満たさなければFailとなる。

評価未実施の場合はR05を生成しない。評価未実施とFailを混同してはならない。

1つのSessionに対してR05は最大1レコードとする。R05は最終評価専用であり、中間評価を保存しない。

#### 評価対象の範囲

評価では、少なくとも以下の観点を考慮できる構造とする。

-   要求・目的を正しく理解していたか。
-   必要な要件・制約を正しく抽出していたか。
-   適切なToolを選定していたか。
-   Toolの選定順序・組み合わせは適切だったか。
-   実装内容は要求に適合しているか。
-   検証は適切に実施されているか。
-   最終成果物は要求された目的を達成しているか。

これらはSession全体の最終判定に用いる評価観点であり、独立した採点項目や複数の最終評価を意味しない。

評価基準の変更に対応できるよう、`evaluation_criteria_version`を保持する。評価基準のバージョンはLogical
Schema VersionおよびPhysical Schema Versionとは独立して管理する。

## 5. レコード間の関連付け

### 5.1 基本構造

Sessionを共通の親とし、各Rレコードは同じ`session_id`を持つ。

``` text
                         Session
                        session_id
                            |
       +------+------+------+------+------+------+
       |      |      |      |      |      |
       v      v      v      v      v      v
      R00    R01    R02    R03    R04    R05
    Context Session Model Inter- Tool  Evalu-
                   Response pretation Call ation

                  R02 / R03 / R04
                 共通時系列リンク
```

R00、R01、R02、R03、R04、R05は`session_id`によって同一Sessionに所属する。

R02、R03、R04は`previous_record_id`によってSession内の時系列を構成する。R03およびR04は必要に応じて`source_response_record_id`によって根拠となったR02を参照する。

R05はSession全体に対する最終評価であり、`session_id`以外の関連IDを持たない。

### 5.2 関連付けの一覧

  -------------------------------------------------------------------------------------
  レコード                関連付けに使用するID          関係
  ----------------------- ----------------------------- -------------------------------
  R00                     `session_id`                  Sessionの共通管理情報

  R01                     `session_id`                  Sessionの状態管理

  R02                     `session_id`,                 所属Session・時系列
                          `previous_record_id`          

  R03                     `session_id`,                 所属Session・時系列・解釈根拠
                          `previous_record_id`,         
                          `source_response_record_id`   

  R04                     `session_id`,                 所属Session・時系列・Tool
                          `previous_record_id`,         Calling要求の根拠
                          `source_response_record_id`   

  R05                     `session_id`                  評価対象Session
  -------------------------------------------------------------------------------------

`previous_record_id`はR02/R03/R04のいずれかの直前レコードを参照する。Session内で最初のR02/R03/R04レコードではNULLとする。

`source_response_record_id`はR02のrecord_idを参照する。R02以外のレコードを参照してはならない。

R00とR01を関連付けるための`pre_session_id`などの専用IDは定義しない。Session
IDはすべてのRレコードで共通とする。

### 5.3 Session ContextとModel Responseの責務分離

R00とR02は同じSession
IDを持つが、記録対象となる処理段階および情報の性質が異なる。

  ---------------------------------------------------------------------------------------
  レコード                            記録対象
  ----------------------------------- ---------------------------------------------------
  R00                                 依頼受付から要件・目的の確定までの対話、Confirmed
                                      Prompt、共通メタデータ

  R02                                 Session成立後にLLMが生成した応答内容
  ---------------------------------------------------------------------------------------

R00に保存したSession成立前の対話をR02に複製しない。Session成立後のLLM応答をR00に追加しない。

R00のConfirmed
PromptはSessionの確定入力条件である。R02はその後のLLM生成出力であり、入力プロンプトや通信パラメータを保持しない。

## 6. Dataset Builder

Dataset Builderは、Raw Dataから目的に応じたTraining
Recordを生成する機能である。

SQLのSELECTやJOINに近い考え方で、IDを使って関連レコードを取得し、必要な情報を抽出・再構成する。

ただし、単純なデータ抽出に限定せず、以下の処理を担当する。

1.  対象レコードの選択
2.  IDによる関連レコードの取得
3.  必要項目の抽出
4.  データの整形・変換
5.  学習用レコードの生成
6.  データ品質の検証
7.  Training Datasetへの出力

### 6.1 学習目的の例

  -----------------------------------------------------------------------
  Dataset                 学習対象                主な入力・出力
  ----------------------- ----------------------- -----------------------
  Dataset A               依頼解釈                Confirmed Prompt →
                                                  Requirements / Tasks

  Dataset B               Tool選定                Requirements → Tool
                                                  Selection / Sequence

  Dataset C               Tool引数構築            Tool Selection →
                                                  Arguments

  Dataset D               エージェント全体        Confirmed Prompt →
                                                  Model Response / Tool
                                                  Call / Final
                                                  Deliverable

  Dataset E               依頼明確化              Ambiguous Request →
                                                  Clarification
                                                  Interaction / Confirmed
                                                  Prompt
  -----------------------------------------------------------------------

同一のRaw
Dataから複数種類のDatasetを生成できること。学習目的に応じて必要なレコードだけを抽出し、Training
Recordとして再構成する。Raw Data自体は変更しない。

R02のModel
ResponseはLLMが生成した出力として利用できる。R03およびR04は、その応答から構造化された解釈・Tool選択情報を抽出して利用する。両者は学習目的に応じて別々に採用できる。

### 6.2 学習データの採用条件

Raw
Dataが存在することや、Sessionが正常終了したことだけを理由に、学習データとして採用してはならない。

Dataset
Builderは、学習用レコードの生成時に、少なくとも以下を考慮できる構造とする。

-   Sessionの成立有無
-   Sessionの処理状態
-   Evaluationの有無
-   人間による中間評価および最終評価
-   データ品質検証の結果
-   対象とする学習目的

Sessionが異常終了または中断した場合、そのSessionを自動的に学習用負例として採用しない。Sessionの失敗と、成果物が要求を満たしていないことは別の概念である。

学習データとしての採用可否は、人間による評価・承認およびデータ品質の検証を経て決定する。

Session成立前の対話も、学習目的に適合し、品質が確認できる場合は採用可能とする。

#### Learning Mode

Learning Dataの収集対象はSession開始時に選択されたLearning Modeに従う。

-   Noneの場合、Raw Dataを生成しない。
-   ResultOnlyの場合、中間評価フィールドはNULLとし、最終成果物に対する評価を収集する。
-   Allの場合、中間段階の評価を該当するR01〜R04に保存し、最終成果物に対する評価をR05に保存する。

## 7. データ管理上の原則

### 7.1 Raw Dataの保護

Raw
Dataは原本として扱い、Dataset生成やSchema変換によって上書きしない。変換結果は別の出力として生成する。

Session中は確定した情報を追加・更新できる。Session終了時にRaw
Dataを確定し、その後は原則変更しない。

### 7.2 項目定義の拡張

項目定義は原則として追加方式とする。

-   新しい項目は追加できる。
-   既存項目の意味は変更しない。
-   意味が異なる項目は新しい名前で追加する。
-   項目の非採用は許容するが、Raw Dataからは削除しない。
-   保持禁止情報は例外としてマスキング・削除する。

項目の説明や補足情報の改善は許容するが、既存データの意味に影響する変更は行わない。

### 7.3 SchemaとEvaluation Criteriaの分離

データ構造のバージョンと評価基準のバージョンは別々に管理する。

データ構造が変わらなくても評価基準が変更される可能性があるためである。

Document Versionは本仕様書の文書変更を管理する。Logical Schema
Versionはレコードの種類・責務・関連付けなど論理構造の変更を管理する。Physical
Schema
Versionは実際の保存形式、項目型、必須条件、制約など物理構造の変更を管理する。

### 7.4 IDの一意性

各Raw
Dataレコードは一意な`record_id`を持つ。すべてのレコードは共通の`session_id`を保持する。

R02、R03、R04は`previous_record_id`によってSession内の発生順序を復元する。

R03およびR04は必要に応じて`source_response_record_id`によって根拠となったR02を参照する。

レコード間の関連付けはIDによって行い、配列内の位置やファイル内の行番号だけに依存しない。

データ収集システムが発行する内部IDと、外部APIなどが発行するIDは区別する。

### 7.5 Session開始時の実行環境とGit Baseline

Session中に学習環境・実行環境が変更されないことを前提とする。環境情報はR00に保存し、R01〜R05には重複して保存しない。

Git Baseline Commit SHAはSession
ID発行時点で確定し、R01に保存する。Session成立前にSession不成立が確定した場合もBaselineへ復元できるようにする。

NormalCompleted以外のすべての終了状態ではBaseline
Commitへ復元する。復元対象の詳細と実装上の例外はRuntime仕様で定義する。

## 8. Schema Versionの管理

本書では、以下の3種類のVersionを区別する。

  ----------------------------------------------------------------------------------------
  Version                             管理対象
  ----------------------------------- ----------------------------------------------------
  Document Version                    本仕様書そのものの変更履歴

  Logical Schema Version              レコードの種類・責務・関連付けなど論理データモデル

  Physical Schema Version             保存形式、項目型、必須条件、制約など物理データ構造
  ----------------------------------------------------------------------------------------

Document VersionとLogical Schema
Versionは同じ番号になるとは限らない。文書上の説明や誤記の修正のみであればDocument
Versionだけを変更できる。論理データモデルに変更があればLogical Schema
Versionを変更する。

Physical Schema
Versionは保存形式・型・制約を確定する工程で管理する。本仕様の段階では未確定であり、`TBD`とする。

R00には、当該SessionのRaw Dataが準拠するLogical Schema
VersionおよびPhysical Schema Versionを記録する。

## 9. 今後の設計工程

本仕様では基本的なレコードの種類と責務、関連付けを定義した。次の工程では以下を順番に決定する。

  ---------------------------------------------------------------------------------------------
  ID                      設計項目                内容
  ----------------------- ----------------------- ---------------------------------------------
  D01                     共通項目                全レコードに共通する項目と責務

  D02                     項目の型                各項目のデータ型

  D03                     必須・任意              必須項目、任意項目、NULL許容条件

  D04                     ID仕様                  record_id、session_id、参照IDの形式と一意性

  D05                     時系列・順序            R02 / R03 / R04の共通時系列リンク

  D06                     Schema定義形式          Schemaの機械可読な定義形式

  D07                     JSONL保存構造           Raw Dataのファイル・レコード保存形式

  D08                     Evaluation構造          中間評価と最終評価の構造

  D09                     データ検証              Raw Dataの整合性・妥当性検証

  D10                     プライバシー            保存禁止情報、マスキング、削除方針

  D11                     Session Lifecycle       Learning Mode、Git Baseline、Commit、復元処理

  D12                     学習データ採用条件      Learning Mode別の収集対象とDataset採用条件
  ---------------------------------------------------------------------------------------------

これらの詳細を決定した後、Schema Manager、Validator、Converter、Dataset
Builderなどの実装仕様を策定する。

## 10. バージョン履歴

  ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
  Version                 Status                  Description
  ----------------------- ----------------------- ----------------------------------------------------------------------------------------------------------------------------------------------------------
  1.0                     Superseded              基本レコード構造、責務、関連付け、Dataset Builderの基本方針を定義

  1.1                     Superseded              Interpretationの責務、Tool Sequence、Sessionの単位と関連付け、失敗データの扱い、Schema Versionの意味を明確化

  1.2                     Superseded              Sessionを依頼から最終応答までの処理ライフサイクル全体として再定義。追加情報の要求・回答を同一Session内で扱う構造に変更

  1.3                     Superseded              Session成立条件を要件・目的が確定したプロンプトの成立時点に変更。Session成立前の対話を独立したRaw
                                                  Dataとして保存する構造を追加。Tool実行基盤上の失敗試行を記録対象から除外

  1.4                     Superseded              Session IDを依頼受付時点で発行し、すべてのRレコードで共通利用する構造に変更。R00をSession
                                                  Contextとして再定義し、共通メタデータを集約。R00とR01の親子関係およびpre_session_idを廃止。Session状態をNormalCompleted / AbnormalEnded /
                                                  Interruptedに整理。Session状態と成果物の要求達成度を独立した評価軸として定義。Toolの実行成否を学習対象から除外し、Tool Callと評価レコードの責務を整理

  1.5                     Superseded              LLMおよびRuntime環境情報の統合、Session中のRaw Data更新と終了後の確定、R02・R04共通Sequence、レコード固有IDと複数レコード対応、Tool
                                                  Resultの削除、最終評価の二値化、Learning Mode（None / ResultOnly / All）の追加、Git Baseline Commitおよび異常終了・中断時の復元方針を定義

  1.5.1                   Draft                   LLM通信ログ全体の保存を廃止し、Session成立後にLLMが生成した全応答内容をR02 Model
                                                  Responseとして保存する構造に変更。入力プロンプトと共通メタデータをR00へ集約。R03 InterpretationおよびR04 Tool
                                                  Callを維持し、R02〜R04の時系列リンクと応答参照を定義。中間評価をR01〜R04の各該当レコードにNULL許容で保持し、R05をSession最終評価専用として整理。Learning
                                                  Mode、Session成立後のTool選択、異常終了・中断時のBaseline復元、Schema Version管理および設計工程一覧を整合化
  ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

------------------------------------------------------------------------

**本書はOCA Learning Data
Betaにおける論理データモデルの基礎仕様である。個々のフィールドの厳密な型・必須条件・詳細な制約、および物理保存形式は後続の設計工程で確定する。**
