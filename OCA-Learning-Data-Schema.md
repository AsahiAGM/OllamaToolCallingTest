# OCA Learning Data Beta

# Data Schema Specification

- **Document Version**: 1.8
- **Logical Schema Version**: 1.8
- **Physical Schema Version**: 0.1.0
- **Status**: Beta
- **Project**: OCA Learning Data Beta
- **Previous Version**: 1.7
- **Purpose**:

  OCAの実行過程と成果物を構造化して記録し、人間による評価・検証を通じて、将来の教師あり学習およびモデル品質改善に再利用可能なデータセットを継続的に構築する。

---

## 1. 目的

本仕様は、OCA（Ollama Coding Agent）の実行過程、LLMとの相互作用、Tool Calling、成果物、および人間による評価を収集・保存するための論理データモデルを定義する。

収集したRaw Dataは、人間による評価・検証を経て、将来的なSFT（Supervised Fine-Tuning）やLoRAなどの学習に利用する。

本仕様ではRaw Dataと学習用データセットを分離する。同じRaw Dataから、異なる学習目的に応じたTraining Datasetを生成できる構造とする。

Sessionの成立・不成立、正常終了・異常終了・中断は、データの保存可否とは別に管理する。ただし、Learning ModeがNoneの場合はRaw Dataを収集しない。

Sessionの失敗や中断を、自動的に学習用負例として扱ってはならない。

## 2. 基本設計方針

### 2.1 Raw DataとTraining Datasetの分離

本仕様では、以下の3種類のデータを区別する。

| データ | 役割 |
|---|---|
| Raw Data | OCAの処理過程、LLMとの相互作用、Tool Calling、関連する対話および評価を記録する原本データ |
| Training Record | 特定の学習目的に合わせてRaw Dataから生成するレコード |
| Training Dataset | 学習対象として選別・検証されたTraining Recordの集合 |

#### Raw Dataの管理

- R00はSession受付時にメモリ上で初期化し、Session成立前の対話やConfirmed Prompt等の情報を更新する。
- R00はSession終了時に確定し、Raw Dataとして一度だけ保存する。
- R01はSession開始時に情報を初期化し、Session終了時に最終状態を確定して保存する。
- R02はLLM応答を受信した時点で初期版を保存する。Tool Calling要求が含まれる場合は、Tool結果が確定した時点で修正版R02を保存する
- R03はInterpretationが生成された時点で初期版を保存する。
- 保存済みR02/R03への中間追加評価は、修正版レコードの作成によって行う。
- R04はSession全体に対する最終評価が実施された場合のみ生成する。
- R04が存在しない場合も、R00〜R03によってRaw Dataを確定できる。
- Raw Dataは原則として確定後に変更しない。
- ただし、機密情報の削除処理に限り、既存Raw Dataの変更を許可する。

### 2.2 Sessionを中心としたレコード管理

Sessionはデータ管理上の共通単位である。

Session IDはユーザーから依頼を受け付けた時点で発行する。要件・目的が確定してSessionが成立するかどうかは、その後の処理によって決まる。

したがって、Sessionの成立前後にかかわらず、同一のSession IDを使用する。

すべてのRaw Dataレコードは`session_id`を保持し、どのSessionに属するデータなのかを識別できるようにする。

各RレコードはSessionを共通の親とする子レコードである。R00とR01など、異なるRレコード間に親子関係は定義しない。

レコード間の参照が必要な場合は、各レコードが持つ個別IDを利用する。

### 2.3 拡張性

収集項目・評価項目・学習関連パラメータは、データ収集期間中に追加できる設計とする。

#### 項目定義の変更

- 既存項目の意味は変更しない。
- 意味が異なる項目が必要になった場合は、新しい項目として追加する。
- 項目の非採用を許容するが、Raw Dataから物理削除しないことを原則とする。
- 通常の修正・訂正では既存Raw Dataを変更せず、修正版レコードを新規作成する。
- 機密情報の削除処理に限り、既存Raw Dataの変更を許可する。

### 2.4 評価データの独立性

評価情報はOCAの生成・実行履歴と区別して管理する。

評価主体はUserおよびAdministrator（ユーザーの管理者）のみとする。

OCA自身、LLM、DataCollector、Validator、Dataset Builderは評価主体としない。

#### 最終評価

- 通常の最終評価レコードは最大１件。
- 評価対象はSession全体の処理によって生成された成果物一式である。
- 最終評価はR04に保存する。訂正する場合は修正版R04を作成できる。
- 評価主体はUserまたはAdministratorとする。
- 評価未実施の場合はR04を生成しない。

#### 中間評価

- 中間評価はLearning Modeに応じて取得する。
- 評価対象となったR02またはR03の該当レコードに保持する。
- R01は中間評価を保持しない。
- `intermediate_evaluation`は複数の評価オブジェクトを保持できる配列とする。
- 各評価オブジェクトは評価主体、評価日時、評価基準Version、スコア、コメントを保持する。
- 評価主体はUserまたはAdministratorとする。
- 評価済みレコードの既存評価を上書きしてはならない。
- 保存済みR02/R03へ評価を追加する場合は、既存レコードを変更するのではなく、評価オブジェクトを追加した修正版R02/R03を作成する。
- 初期保存前に取得した評価は、初期版レコードの`intermediate_evaluation`に含めることができる。
- 初期保存後に取得した評価は、必ず修正版として記録する。

中間評価とSession全体の最終評価は別の概念である。

### 2.5 Sessionの失敗と学習データの区別

Sessionの正常終了・異常終了・中断は、処理ライフサイクルの状態を示す。これらの状態だけで学習データとしての採否を決定しない。

特に、Sessionの異常終了や中断を、そのままOCAの学習用負例として扱ってはならない。

OCAの能力を評価するための中心的な情報は、Session終了後の成果物が要求された目的・要件を達成しているかどうかである。

Learning Dataの収集有無および収集する評価情報の範囲は、Session開始時に選択されたLearning Modeに従う。

| Learning Mode | 収集・評価方針 |
|---|---|
| None | Learning Dataを収集しない |
| ResultOnly | 中間評価をユーザーに求めず、最終成果物の評価のみ取得する |
| All | 中間段階および最終成果物について、ユーザーに評価を求める |

ResultOnlyにおいて処理を継続することは、中間判断をユーザーが承認したことを意味しない。

### 2.6 Session成立前データの保持

Session成立前の依頼明確化・追加情報取得の過程も、Learning ModeがNone以外の場合はRaw Dataとして保存する。

要件・目的を確定できずSessionが成立しなかった場合も、Session IDを持つ管理単位として記録する。

Sessionの成立有無によってSession IDや共通メタデータの扱いを変更しない。

#### 保存先と保存タイミング

- Session成立前のユーザー入力・OCA応答はR00に保持する。
- R00はSession受付時にメモリ上で初期化し、対話の進行に応じて内容を更新する。
- R00はSession終了時に確定し、Raw Dataとして一度だけ保存する。
- Session成立後のLLMとの相互作用はR02に保存する。
- Session成立後にOCAが生成した構造化された解釈はR03に保存する。

## 3. Sessionの定義

**Sessionとは、ユーザーからの1つの依頼に対して発行される一連の処理管理単位であり、要件・目的の明確化から、ToolCallingTaskの設計、開発・検証処理、最終応答までを管理する単位である。**

Session IDは依頼受付時点で発行する。ただし、Sessionとして処理を開始するためには、要件・目的が確定していなければならない。

要件・目的を確定できなかった場合は、Session不成立として扱う。

### 3.1 Session IDの発行と成立

Session IDの発行とSessionの成立は異なる。

| 概念 | 意味 |
|---|---|
| Session IDの発行 | ユーザーから依頼を受け付け、その依頼を管理するIDを割り当てること |
| Session成立 | 要件・目的が確定し、ToolCallingTaskを設計できる状態になること |
| Session終了 | 正常終了・異常終了・中断のいずれかによって処理を終えること |

#### Session IDの管理

- Session IDは依頼受付時点で発行する。
- Session不成立の場合もSession IDは存在する。
- Session成立前の対話とSession成立後の処理は、同一のSession IDで管理する。

### 3.2 Session成立条件

Sessionが成立するためには、少なくとも以下が確定している必要がある。

- ユーザーの要求
- 達成すべき目的
- ToolCallingTaskを設計するために必要な情報

これらが確定したプロンプトをSessionの開始入力とする。

要件・目的が不明確な場合は、追加情報を要求して明確化を試みる。必要な情報を確定できないまま処理を終了した場合、Sessionは不成立とする。

### 3.3 SessionとPromptの違い

| 用語 | 定義 |
|---|---|
| Session | 1つの依頼に対する処理管理単位 |
| Prompt | LLMに送信する入力 |
| Confirmed Prompt | Sessionを成立させるための要件・目的が確定したプロンプト |
| ToolCallingTask | 確定した要求・目的を達成するために設計されたTool実行計画 |
| Model Response | Session成立後にLLMが生成した応答内容 |

#### Confirmed Prompt

Confirmed PromptはSession成立時に確定した入力条件を示す。

- Confirmed PromptはR00に保存する。
- Confirmed PromptはSessionを成立させるための確定入力条件である。
- Confirmed Promptは、Session成立後に行われる各LLM呼び出しの入力messages全体を意味しない。

#### Session成立後のLLM入力

Confirmed Promptとは別に、Session成立後にLLMへ送信される入力情報もRaw Dataの保存対象とする。

保存対象には、少なくとも以下を含む。

- LLMへ送信するmessagesおよびその内容
- システムプロンプトなど、LLMの判断材料となる入力
- Tool定義およびToolの利用可能性を示す情報
- Tool実行後にLLMへ返されるToolResult
- LLMの判断材料として利用されるその他の入力データ

これらはSession内の発生順序と関連関係を保持して記録する。

LLMへの入力に含まれないRuntime内部情報や、実行環境上の管理情報は、この入力履歴の保存対象には含めない。

### 3.4 Session内の処理ライフサイクル

以下はSession内の処理ライフサイクルを示す。Learning Modeによる収集範囲の違いも含む。

```text
[ユーザーから依頼を受領]
           |
           v
[Learning Modeを選択]
           |
           v
[Session IDを発行]
           |
           +--------------------------------+
           | Learning ModeがNone以外        |
           v                                |
[R00・R01の管理を開始]                      |
           |                                |
           +--------------------------------+
           |
           v
[Git Working TreeのClean確認]
           |
           +---- Cleanではない
           |        |
           |        v
           |   [ユーザーにCleanを要求]
           |        |
           |        v
           |   [同一Session IDで待機]
           |        |
           |        +---- Clean確認成功 ----+
           |        |                       |
           |        +---- ユーザーが中断     |
           |                 |               |
           |                 v               |
           |          [Interrupted]          |
           |          [Baselineなし]         |
           |          [復元しない]           |
           |                                 |
           +---- Cleanである ----------------+
                    |
                    v
       [Learning ModeがNone以外か]
                    |
          +---------+---------+
          |                   |
         Yes                  No
          |                   |
          v                   v
 [Git HEADを取得]       [Baseline取得なし]
          |                   |
          v                   |
 [Baseline Commit SHA記録]    |
          |                   |
          +---------+---------+
                    |
                    v
             [要件・目的の分析]
                    |
                    v
              [曖昧さの検出]
                    |
          +---------+---------+
          |                   |
        曖昧あり             曖昧なし
          |                   |
          v                   |
   [追加情報をユーザーに要求] |
          |                   |
          v                   |
   [回答をR00に記録]           |
          |                   |
          +---- 分析に戻る ----+
                    |
                    v
          [Confirmed Prompt確定]
                    |
                    v
              [Session成立]
                    |
                    v
        [ToolCallingTaskを設計]
                    |
                    v
       [Tool実行シーケンスを確定]
                    |
                    v
             [LLMを呼び出す]
                    |
                    v
       　　　[初期版R02を保存]
                    |
                    v
       [Learning ModeがAllか]
                    |
          +---------+---------------+
          |                         |
         Yes                       No
          |                         |
          v                         |
[R02中間評価を取得]                  |
          |                         |
          +---------+---------------+
                    |
                    v
              [初期版R03を保存]
                    |
                    v
       [Learning ModeがAllか]
                    |
          +---------+---------------+
          |                         |
         Yes                        No
          |                         |
          v                         |
[R03中間評価を取得]                   |
          |                         |
          +---------+---------------+
                    |
                    v
       [確定済みシーケンスに従い]
               [Toolを実行]
                    |
                    v
       [Tool結果を含む修正版R02を保存]
                    |
                    v
       [次の処理が必要か判定]
                    |
          +---------+---------+
          |                   |
         Yes                  No
          |                   |
          +---- LLM呼び出しへ  |
                              v
                       [成果物を検証]
                              |
                              v
                       [処理結果を判定]
                              |
              +---------------+---------------+
              |               |               |
          正常に完了      異常により失敗    意図的に中断
              |               |               |
              v               v               v
      [Completed] [AbnormalEnded]  [Interrupted]
              |               |               |
              +---------------+---------------+
                              |
                              v
                 [Learning ModeがNone以外か]
                              |
                    +---------+---------+
                    |                   |
                   Yes                  No
                    |                   |
                    v                   v
             [Completedか]  [Git復元管理なし]
                    |
          +---------+---------+
          |                   |
         Yes                  No
          |                   |
          v                   v
     [Git Commit]       [Baselineが存在するか]
     [SHAを記録]                |
                         +------+------+
                         |             |
                        Yes            No
                         |             |
                         v             v
                  [Baselineへ復元] [復元しない]
                         |             |
                         +------+------+
                                |
                                v
                     [R00～R03を確定]
                                |
                                v
                     [最終評価を行うか]
                                |
                       +--------+--------+
                       |                 |
                      Yes                No
                       |                 |
                       v                 |
                 [R04を作成]             |
                       |                 |
                       +--------+--------+
                                |
                                v
                       [Raw Data全体を確定]
```

R02/R03の初期保存後に中間評価が追加された場合は、既存レコードを変更せず、評価を追加した修正版を作成する。Tool Calling要求を含むR02については、Tool結果が確定した時点で修正版を作成する。

#### Session IDの発行とClean確認

- Session IDはユーザーから依頼を受領した時点で発行する。
- Git Working TreeのClean確認に失敗した場合も、同一依頼に対するSession管理単位は維持する。
- ユーザーがWorking TreeをCleanにするまで、同一Session IDで待機する。
- Clean確認成功後に後続処理へ進む。
- Clean確認待機中にユーザーが処理を中断した場合は、Session不成立としてInterruptedで終了する。
- この場合、Baselineは未取得であるため、Git復元処理は実行しない。

#### Git Baseline

- Git Working TreeのClean確認は、Learning Modeにかかわらず必須とする。
- Learning ModeがNoneの場合は、Baseline Commit SHAの取得・保存を行わない。
- Learning ModeがNone以外の場合は、Clean確認成功後にGit HEADを取得し、Baseline Commit SHAとして記録する。

#### Session成立後の処理

- Session成立前の対話はR00に保存する。
- Session成立後のLLMとの相互作用はR02に保存する。
- OCAが生成した構造化された解釈はR03に保存する。
- Learning ModeがAllの場合は、対象となるR02およびR03に対して中間評価を取得する。
- ResultOnlyでは中間評価を取得しない。

#### Raw Dataの確定

- Session終了時に、生成済みのR00〜R03を確定する。
- ユーザーが最終評価を実施した場合はR04を追加し、Raw Data全体を確定する。
- 最終評価が実施されない場合も、R00〜R03のみでRaw Data全体を確定できる。
- Learning ModeがNoneの場合、Learning Data用のRaw Dataレコードは生成しない。

### 3.5 ToolCallingTaskと実行シーケンス

Tool選択はSession成立後に行う。

Session成立後、OCAは確定した要件・目的に基づいてToolCallingTaskを設計し、Tool実行前に実行シーケンスを確定する。

確定したシーケンスは、基本設計ではSessionの最後まで変更しない。

#### TaskおよびToolの実行順序

ToolCallingTaskは前段階の実行結果を必要とする直列処理として設計する。

したがって、TaskおよびToolの実行順序は確定したシーケンスに従い、前後してはならない。

例えば、以下のような処理順序とする。

```text
Task A: 読む
   |
   v
Task B: 変更する
   |
   v
Task C: 検証する
```

後続Taskは前段階の実行結果を必要とするため、実行順序の入れ替えは認めない。

#### Tool Calling要求と確定済み計画の不一致

Session中にLLMが生成したTool Calling要求が、確定済みのToolCallingTaskまたは実行シーケンスと一致しない場合、その不一致だけを理由としてSessionをInterruptedとしてはならない。

- Tool Calling要求と確定済み計画との不一致は、Sessionの処理過程として記録する。
- 当初の不一致を、後続の自己修正によってなかったことにしてはならない。
- 不一致は後続処理および最終成果物の評価対象とする。

一方、確定済みのToolCallingTaskまたは実行シーケンスそのものを変更する必要がある場合は、現在のSessionをInterruptedとして終了する。変更後の計画は新しいSessionで実行する。

Sessionを継続したまま、確定済みの計画または実行シーケンスを変更してはならない。

#### Runtimeに委ねる事項

確定済み計画と一致しないTool Calling要求をRuntimeがどのように扱うかは、本仕様では規定しない。

具体的には、以下の実行制御はRuntime仕様で定義する。

- 計画と一致しないTool Calling要求をDispatcherへ渡すかどうか。
- 要求を拒否する場合に、LLMへどのような結果を返すか。
- LLMに再判断を求める場合の処理方法。
- Tool Calling要求の不一致をどのような形式で記録するか。

ただし、いずれの処理を採用する場合も、確定済み計画をSession内で変更してはならない。また、不一致の発生履歴をRaw Dataから失ってはならない。

#### Interrupted時のGit復元

Interruptedの場合は、Learning ModeがNone以外であり、Baseline Commit SHAが確定している場合に限り、Baseline CommitへWorking Treeを復元する。

- Baseline Commit SHAが未確定の場合は、復元処理を実行してはならない。
- Git Working TreeのClean確認に失敗した状態でSessionがInterruptedとなった場合は、ユーザーの既存変更を保護するため、Git復元操作を一切実行しない。
- Learning ModeがNoneの場合は、本仕様に基づくBaseline情報の保存および復元管理を行わない。必要な復元はユーザーが手動で行う。

### 3.6 Sessionの終了状態

Sessionの終了状態は以下の3種類とする。

| Status | 意味 | 終端状態 |
|---|---|---|
| Completed | 計画された処理を正常に完了した | はい |
| AbnormalEnded | 予期しない障害によって処理を完了できなかった | はい |
| Interrupted | 意図的な処理中断、またはSession不成立によって終了した | はい |

Session内部のLifecycle管理では、PendingおよびRunningも使用する。

ただし、Raw Dataとして確定保存されるR01のstatusには、終端状態のみを保存する。

- Completed
- AbnormalEnded
- Interrupted

#### Git Commitおよび復元との関係

Learning ModeがNone以外の場合、以下のように扱う。

- `Completed`の場合、Sessionの成果物をGit Commitし、そのSHAを記録する。
- `AbnormalEnded`の場合、Baseline Commit SHAが確定していれば、Git CommitせずBaseline Commitへ復元する。
- `Interrupted`の場合、Baseline Commit SHAが確定していれば、Git CommitせずBaseline Commitへ復元する。
- Session不成立の場合もInterruptedとして扱う。ただし、Baseline Commit SHAが未確定の場合は復元しない。

Baseline Commit SHAがNULLの場合は、いかなる終了状態であってもBaselineへの復元処理を実行してはならない。

特に、Git Working TreeのClean確認に失敗した状態でSessionがInterruptedとなった場合は、Baselineが存在しないため復元しない。これはユーザーの既存変更を保護するための例外である。

Learning ModeがNoneの場合はLearning Dataを収集しないため、本仕様に基づくBaseline情報の保存や復元管理は行わない。必要な復元はユーザーが手動で行う。

復元対象の詳細（tracked/untracked/ignored files等）、Working Treeの事前条件、復元失敗時の処理はRuntime仕様で定義する。本仕様は復元コマンドや実装手順を規定しない。

#### Completed

確定したToolCallingTaskおよび実行シーケンスに従い、計画された処理をすべて完了した状態。

Completedは、要求・目的を達成したことを意味しない。成果物が要求を満たしているかどうかは、Session終了後の人間による評価で判定する。

#### AbnormalEnded

処理上のエラーによって、計画された処理を完了できなかった状態。

例：

- Tool実行基盤のリトライ上限に到達した。
- OCAまたはアプリケーションの処理上のエラーが発生した。
- その他の技術的な理由によって計画を完了できなかった。

LLM通信障害やTool実行基盤の障害などの運用上の詳細は、OCA Learning Dataではなく運用ログで管理する。Learning Dataには運用障害の生ログを保存しない。

ただし、運用障害に関する情報がLLMへの入力として利用された場合、そのLLM入力に含まれる情報はR02の保存対象となる。

#### Interrupted

意図的な処理中断、またはSession不成立によって処理を終了した状態。

中断理由には、少なくとも以下を含める。

- ユーザーによる中断
- OCAの制御判断による中断
- Tool選択・実行計画の変更が必要になったための中断
- 要件・目的を確定できなかったためのSession不成立

Session成立前に要件・目的を確定できずに終了した場合も、Session IDを持つ管理単位として記録し、`Interrupted`とする。

### 3.7 Sessionの状態と成果物評価の分離

Sessionの状態と、成果物の要求達成度は独立した評価軸とする。

#### 軸A：Sessionの処理状態

- Completed
- AbnormalEnded
- Interrupted

Sessionの処理がどのように終了したかを示す。

#### 軸B：人間による最終成果物評価

- Pass
- Fail

Sessionによって生成された成果物が、ユーザーの要求・目的を満たしたかどうかを示す。

両者を同一視してはならない。

- Completedであっても、成果物が要求を満たしていなければFailと評価される。
- AbnormalEndedまたはInterruptedの場合も、評価可能な成果物が存在すれば評価できる。
- 評価を実施していない場合はR04を生成しない。
- 評価未実施とFailを混同してはならない。

### 3.8 Learning Mode

OCAは起動時にLearning Modeを選択する。Learning ModeはLearning Dataの収集有無およびユーザー評価を取得する範囲を決定する。

| Mode | Description |
|---|---|
| None | Learning Dataを収集しない |
| ResultOnly | 中間段階のユーザー評価を求めず、最終成果物のみ評価を取得する |
| All | 中間段階および最終成果物について、ユーザーに逐一評価を求める |

#### None

Learning Dataを収集しない。通常のOCAとして稼働し、Learning Data用のRaw Dataレコードを生成しない。

Git Baselineおよび復元に関するLearning Dataの記録も行わない。必要な復元はユーザーが手動で行う。

#### ResultOnly

Sessionの実行履歴を収集する。

要件分析・定義、Interpretation、Tool Callingなどの中間判断について、ユーザーによる評価を求めない。

- 中間評価フィールドはNULLとする。
- 処理を継続することは、ユーザーが実際に承認したことを意味しない。
- 最終成果物についてのみユーザー評価を取得する。

#### All

Sessionの実行履歴を収集する。

要件分析・定義、Interpretation、Tool Callingなどの中間段階でユーザーに評価を求める。

- 評価結果は対応するR02またはR03レコードの中間評価フィールドに保存する。
- 評価がまだ行われていない場合はNULLとする。
- R03とR02は、それぞれ異なる能力を評価するための独立した情報として扱う。

#### R02とR03の中間評価

- R03の評価では、ユーザーの依頼を正しく理解し、適切なRequirementsおよびTasksを設計できているかを評価する。
- R02の評価では、LLMが生成したTool Calling要求について、Tool選択および引数が適切であるかを評価する。

R03のTasksとR02のtool_callsの相互整合性は、個々の中間評価では確定しない。両者の整合性を含むOCAの能力は、Session終了後の最終成果物評価を通じて評価する。

途中で不整合が検出され、LLMがTool Calling要求を修正した場合も、当初の不整合をなかったものとして扱わない。

最終成果物の評価では、計画とTool Calling要求の不整合が成果物に与えた影響を考慮する。最終評価はR04に保存する。

#### 中間評価の更新禁止

- 中間評価は、同一レコード内に複数の評価オブジェクトを保持できる。
- 各評価オブジェクトは独立した評価結果として扱う。
- 既存の評価結果を上書き・変更してはならない。
- 保存後の評価追加は「修正版作成」と明記する。
- Sessionの成果物に対してユーザーから修正要求があった場合、修正処理は新しいSessionとして実行する。
- 既存Sessionの確定済みRaw Dataは、通常の修正では変更しない。

修正前後のSessionを関連付けるための専用ステータスや専用IDは、本仕様では定義しない。

#### Learning ModeとRaw Data

- NoneではRaw Dataを生成しないため、Learning Modeを含むLearning Data用メタデータも保存しない。
- ResultOnlyおよびAllでは、R00の`learning_mode`に選択されたモードを記録する。

## 4. レコード構造

本仕様では、Sessionを中心とするRaw Dataレコードとして以下の5種類を定義する。

| ID | レコード | 主な責務 |
|---|---|---|
| R00 | Session Context | Session ID、共通メタデータ、Session成立前の対話、Confirmed Prompt |
| R01 | Session | Sessionの状態・開始・終了・Git情報 |
| R02 | Model Interaction | Session成立後のLLM入力・応答・Tool実行結果を含む相互作用履歴 |
| R03 | Interpretation | OCAによる依頼の解釈結果、要件・制約・タスク |
| R04 | Evaluation | Session全体と最終成果物に対する人間の評価 |

各レコードは固有の`record_id`を持つ。すべてのレコードは共通の`session_id`を保持する。

#### レコードの生成数

通常レコードの生成数は、以下のとおりとする

- R00およびR01は、Sessionごとに通常レコードを１件とする
- R02およびR03は、複数レコードを許容する
- R04は、Sessionごとに通常レコードを最大１件とする

R00~R04のすべてについて、修正版レコードの作成を許容する。修正版レコードは通常レコードとは別枠で追加でき、上記の通常レコード生成数には含めない。
ただし、修正元レコード１件に対して直接の修正版を作成できるのは最大１件とし、修正履歴は分岐しない線形構造とする。

R00はSession成立前の対話履歴と共通メタデータを管理する。R01〜R04は同じSession IDを共有するレコードである。

各レコード間に親子関係は定義しない。Sessionを共通の親とする兄弟関係として扱う。

### 4.0 共通項目

R00〜R04のすべてのレコードは、以下の共通項目を保持する。

| 項目 | 内容 |
|---|---|
| `record_id` | レコード固有ID |
| `session_id` | 所属Session ID |
| `correction_of_record_id` | 修正版レコードが直接修正する対象のRecord ID。通常レコードではNULL |
| `logical_schema_version` | Logical Schema Version |
| `physical_schema_version` | Physical Schema Version |
| `oca_version` | OCA Version |
| `collector_version` | DataCollector Version |
| `environment` | 実行環境情報 |

共通項目はR00だけでなく、R01〜R04にも保持する。
以下R01~R04の項目にはそれぞれ定義された項目に加え、これら共通項目も持つものとする。

各レコードの固有項目は、共通項目と区別して定義する。

JSON Schemaでは共通項目を共通定義として管理し、各レコード定義から参照できる構造とする。

### 4.1 R00. Session Context

**責務：Sessionの識別、共通メタデータ、Session成立前の対話履歴、および確定した入力プロンプトを記録する。**

ユーザーから依頼を受け付けた時点で作成する。Sessionが成立した場合も、成立しなかった場合も、Learning ModeがNone以外であれば保存する。

#### 保存項目

| 項目 | 内容 |
|---|---|
| `record_id` | R00レコード固有ID |
| `session_id` | Sessionの一意なID |
| `created_at` | 依頼受付・Session ID発行日時 |
| `logical_schema_version` | Logical Schemaのバージョン |
| `physical_schema_version` | Physical Schemaのバージョン |
| `learning_mode` | ResultOnly / All |
| `oca_version` | OCAのバージョン |
| `collector_version` | データ収集システムのバージョン |
| `environment` | LLMおよびRuntimeの実行環境情報 |
| `initial_request` | 最初にユーザーから受け取った依頼 |
| `pre_session_interactions` | Session成立前の対話履歴 |
| `confirmed_prompt` | Session成立時に確定したプロンプト |

#### initial_request

`initial_request`には、ユーザーから最初に受け付けた依頼内容を保存する。

#### pre_session_interactions

`pre_session_interactions`には、initial_requestを受け付けた後からConfirmed Promptが確定するまでに発生した追加の対話を保存する。

例えば、以下を含む。

- OCAによる追加情報要求
- ユーザーからの追加回答
- OCAによる再分析・応答

initial_requestの内容を重複して保存しない。

#### confirmed_prompt

`confirmed_prompt`にはSession成立時に確定した入力プロンプトを保存する。

これはSessionの入力条件を示すメタデータであり、Session成立後に行われる各LLM呼び出しのrequest_messagesや通信ログを意味しない。

#### learning_mode

`learning_mode`にはResultOnlyまたはAllを記録する。

Noneの場合はRaw Dataを生成しないため、本項目も保存しない。

#### environment

`environment`には、Session中に使用するLLMおよびRuntimeの実行環境情報をまとめて保持する。

LLMとRuntimeを別々のトップレベル項目として管理せず、同一の`environment`オブジェクト内に保持する。

記録対象には、少なくとも以下を含める。

- LLM Provider
- Model Name
- Model Versionまたはモデル識別情報
- Runtimeの種類・バージョン
- OS
- CPU / GPU
- その他、実行結果に影響する環境情報

Session中のLLMモデルまたはRuntime構成の変更は許可しない。変更が必要になった場合は、現在のSessionをInterruptedとして終了し、新しいSessionとして実行する。

#### 保存・確定タイミング

- R00は依頼受付時点で作成する。
- Session成立前の対話やConfirmed Promptは、生成・確定した段階でR00へ追加・更新する。
- R00はSession終了時に確定する。
- Session終了後は原則変更しない。

### 4.2 R01. Session

**責務：Sessionの処理状態、ライフサイクル、およびGit Baseline / Commit情報を記録する。**

#### 保存項目

| 項目 | 内容 |
|---|---|
| `record_id` | R01レコード固有ID |
| `session_id` | Sessionの一意なID |
| `status` | Completed / AbnormalEnded / Interrupted |
| `started_at` | Session成立日時 |
| `completed_at` | Session管理単位の終了日時 |
| `interruption_reason` | 中断理由 |
| `baseline_commit_sha` | Clean確認成功後に取得したBaseline Commit SHA |
| `final_commit_sha` | Completed時の最終Commit SHA |

#### Session ID

`session_id`はR00と共通のIDである。

Session成立前に処理が終了した場合も、Session管理単位は存在するため、R01を作成して状態を記録する。

#### status

Session管理単位が終了した時点で、以下のいずれかを設定する。

- Completed
- AbnormalEnded
- Interrupted

PendingおよびRunningはSession内部のLifecycle管理状態であり、確定保存されるR01のstatusには使用しない。

R01が確定保存される時点でstatusは必ず終端状態となり、NULLにはならない。

#### 保存タイミング

- R01はSession開始時にメモリ上で初期化する。
- Sessionの処理中は必要な情報をメモリ上で更新する。
- Session終了時に最終状態を確定し、Raw Dataとして一度だけ保存する。
- プロセスの突然停止によってR01が保存されなかった場合は、Recovery Managerが未完了Sessionを検出し、Recovery処理を行う。

#### started_at / completed_at

- `started_at`はSessionが成立した日時を示す。
- Session不成立の場合はNULLとする。
- `completed_at`はCompleted、AbnormalEnded、Interruptedのいずれの場合も、Session管理単位の終了日時を示す。
- Sessionが終了するまでは`completed_at`をNULLとする。

Session不成立の場合は`status`を`Interrupted`とし、`interruption_reason`にSession不成立の理由を記録する。

#### Git Baseline

Git Working TreeのClean確認に失敗した場合はSessionを成立させず、ユーザーにWorking TreeをCleanにするよう要求する。

この場合、Session IDは維持し、ユーザーがCleanにするまで同一Session管理単位で待機する。Clean確認が成功した場合は、同一Session IDのまま後続処理へ進む。

Clean確認に失敗した場合は、以下のように扱う。

- Baseline Commit SHAは取得・記録しない。
- ユーザーの既存変更を保護するため、Baselineへの復元処理を実行してはならない。
- Clean確認待機中にユーザーが処理を中断または終了した場合は、Session不成立としてInterruptedで終了する。
- この場合、`started_at`はNULLとし、`completed_at`に管理単位の終了日時を記録する。

`baseline_commit_sha`は、Learning ModeがNone以外であり、Git Working TreeのClean確認が成功した後に取得したGit HEADを記録する。

Baselineの取得・記録はSession成立より前に行う。これにより、Session成立前の不成立やSession成立後の異常終了・中断でも、Clean確認成功時点の状態へ復元できるようにする。

Clean確認が成功する前のGit HEADはBaselineとして採用してはならない。

Learning ModeがNoneの場合はBaseline Commit SHAを取得・記録しない。

#### final_commit_sha

Completedの場合は成果物のGit Commitを実施し、そのCommit SHAを`final_commit_sha`に記録する。

AbnormalEndedまたはInterruptedの場合はGit Commitを実施せず、`final_commit_sha`はNULLとする。

`final_commit_sha`は、Sessionによって生成された成果物を含むGit CommitのSHAを示す。

#### Learning Mode None

Learning ModeがNoneの場合はRaw Dataを収集しないため、本レコードも生成しない。

### 4.3 R02. Model Interaction

**責務：Session成立後のLLMへの入力、LLMが生成した応答、およびTool実行後にLLMへ返される情報を、相互作用の履歴として記録する。**

R02は、従来のLLM生成出力だけを保存するレコードではない。

LLMが判断材料として利用する情報と、その入力に対してLLMが生成した応答を、Session内の発生順序および関連関係を保持して記録する。

LLMへの入力情報を保存対象外としてはならない。

#### レコード単位

R02はLLMとの相互作用を管理する単位とする。

原則として、1回のLLM呼び出しに対する入力と応答を1つのR02レコードとして管理する。

Tool実行後にLLMへ返されるToolResultは、対応するTool Calling要求との関連を保持し、相互作用履歴の一部として記録する。

#### 保存項目

| 項目 | 内容 |
|---|---|
| `record_id` | R02レコード固有ID |
| `session_id` | 所属Session |
| `previous_record_id` | 直前の通常R02 / R03レコードのID |
| `created_at` | Raw Dataレコード自体の生成日時 |
| `request_messages` | LLMへ送信した入力messages |
| `tool_definitions` | LLMに提示したTool定義 |
| `response` | LLMが生成した応答内容 |
| `tool_results` | Tool実行後に得られた結果 |
| `tool_errors` | Tool実行時のエラーのうち、LLMへ返された情報 |
| `intermediate_evaluation` | R02に対する中間評価。未評価の場合NULL |

`created_at`はRaw Dataレコードを生成した日時を示す。
相互作用や解釈の発生日時とは区別する。

修正版レコードの場合も、修正版自身の生成日時を記録する。
修正元レコードの生成日時を引き継いではならない。

ただし、intermediate_evaluationは未評価状態をNULLで表現するため、
配列型であってもNULLを許容する例外とする。
評価済みの場合は1件以上の評価オブジェクトを持つ配列とする。

`previous_record_id`は、通常レコードのR02/R03処理順序を管理する。

修正版R02レコードは、通常のR02/R03処理順序チェーンに含めない。修正版と修正元の関係は`correction_of_record_id`によって管理する。

修正版自身の`created_at`およびRaw Data上の追記位置は、通常のR02/R03処理順序を変更するものではない。

#### request_messages

`request_messages`には、LLMへ実際に送信した入力messagesを保存する。

保存対象には、少なくとも以下を含む。

- system message
- user message
- assistant message
- tool message
- ToolResultを含むmessages
- その他、LLMへ送信した入力messages

LLMに送信されたmessagesの内容と順序を保持する。

Confirmed Promptだけを保存して、Session成立後の各LLM呼び出しの入力messagesを省略してはならない。

#### tool_definitions

`tool_definitions`には、当該LLM呼び出しでLLMに提示したTool定義を保存する。

Tool名、説明、引数のSchemaなど、LLMがToolを選択・呼び出す際の判断材料となる情報を含める。

Tool定義はSession中に変更されないことを基本とする。ただし、実際にLLMへ提示した内容を記録し、後からRuntime側のTool定義を参照して過去の入力を再構成する方式に依存してはならない。

#### response

`response`には、LLMが生成した応答内容を保存する。

応答の構造は、Ollama Chat APIのAssistant応答構造に合わせる。

保存対象には、少なくとも以下を含める。

- `content`：LLMが生成した通常のテキスト応答
- `tool_calls`：LLMが生成したTool Calling要求の配列
- `thinking`：Thinking対応モデルが返す思考関連フィールド

各フィールドの存在や内容は、使用するモデルおよび応答内容に依存する。

#### tool_results

`tool_results`には、Tool Calling要求に基づくTool実行後に得られた結果を保存する。

Tool Calling要求と対応するToolResultは、相互に関連付けられる構造とする。

ToolResultには、少なくとも以下を含める。

- 対応するTool Calling要求を識別する情報
- Tool実行によって得られた結果
- LLMへ返された結果の内容

Tool実行結果と、LLMへ返されたToolResultの内容が異なる場合は、両者を区別できる構造とする。

ToolResultが後続のLLM入力messagesに含まれる場合、その内容は`request_messages`にも含まれる。

#### tool_errors

`tool_errors`には、Tool実行時に発生したエラーのうち、LLMへ返された情報を保存する。

LLMが後続の判断材料として利用したエラー情報を、相互作用履歴から欠落させてはならない。

LLMに返されない運用上の詳細なエラーログは、本項目の保存対象外とする。

#### intermediate_evaluation

R02に対する中間評価を配列として保持する。

各評価オブジェクトは以下を保持する。

- `evaluator`
- `evaluated_at`
- `evaluation_criteria_version`
- `scores`
- `comments`

`evaluator`はUserまたはAdministratorとする。

複数の評価主体による評価を同一R02内に保持できる。

未評価はnull、空配列は使わない。

OCA自身による評価は行わず、OCAを評価主体として保存してはならない。

既存の評価結果を上書きしてはならない。

#### 保存対象外

R02はLLMとの相互作用履歴を保存するレコードであり、すべてのRuntime内部情報や通信ログを保存するものではない。

以下は原則として保存対象外とする。

- LLMへの入力に含まれないRuntime内部情報
- LLMに渡されない内部管理用データ
- 通信障害、タイムアウト等の運用ログ
- 実行環境の詳細な診断ログ
- LLMの判断材料として利用されないデータ

ただし、運用障害やエラーの情報がLLMへの入力に含まれた場合は、その入力内容を`request_messages`等に保存する。

#### 時系列と関連付け

R02は1 Sessionに複数存在する。

各レコードの`record_id`は固有であり、R03と共通の時系列リンクを構成する。

Session内でLLMに渡された情報、LLMの応答、Tool実行結果の順序および関連関係を復元できること。

### 4.4 R03. Interpretation

**責務：Session成立後、Confirmed Promptに基づいてOCAが生成した要件・制約・タスクの構造化された解釈を記録する。**

OCAがConfirmed Promptをどのように解釈し、どのような要件・制約・タスクに分解したかを記録する。

Tool Calling要求はLLMが生成した出力であるため、R02の`response.tool_calls`に保存する。R03にはTool Calling要求そのものを重複して保存しない。

R03の`tasks`は、OCAが解釈・分解したタスクおよび実行順序を保持する。実際にLLMが生成したTool名および引数とは区別する。

#### 保存項目

| 項目 | 内容 |
|---|---|
| `record_id` | R03レコード固有ID |
| `session_id` | 所属Session |
| `previous_record_id` | 直前の通常R02 / R03レコードのID |
| `source_response_record_id` | 解釈の根拠となったR02レコードID |
| `requirements` | 抽出した要件 |
| `constraints` | 制約条件 |
| `tasks` | 分解したタスクおよび実行順序 |
| `assumptions` | OCAが置いた仮定 |
| `ambiguities` | 解釈できなかった点 |
| `created_at` | Raw Dataレコード自体の生成日時 |
| `intermediate_evaluation` | R03に対する中間評価。未評価の場合NULL |

ただし、intermediate_evaluationは未評価状態をNULLで表現するため、
配列型であってもNULLを許容する例外とする。
評価済みの場合は1件以上の評価オブジェクトを持つ配列とする。

`created_at`はRaw Dataレコードを生成した日時を示す。
相互作用や解釈の発生日時とは区別する。

修正版レコードの場合も、修正版自身の生成日時を記録する。
修正元レコードの生成日時を引き継いではならない。

`previous_record_id`は、通常レコードのR02/R03処理順序を管理する。

修正版R03レコードは、通常のR02/R03処理順序チェーンに含めない。修正版と修正元の関係は`correction_of_record_id`によって管理する。

修正版自身の`created_at`およびRaw Data上の追記位置は、通常のR02/R03処理順序を変更するものではない。

#### Interpretationの保存単位

Interpretationは1つのSessionに複数存在することを許容する。

過去の解釈を上書きせず、新しい解釈を別レコードとして保存する。

本レコードにはOCA自身が生成した解釈のみを保存する。人間が修正した内容や正解として作成した解釈を混在させない。

#### source_response_record_id

`source_response_record_id`は、解釈の根拠となったR02を参照する。

対応するR02が存在しない場合はNULLを許容する。

#### intermediate_evaluation

R03に対する中間評価を配列として保持する。

各評価オブジェクトは以下を保持する。

- `evaluator`
- `evaluated_at`
- `evaluation_criteria_version`
- `scores`
- `comments`

`evaluator`はUserまたはAdministratorとする。

複数の評価主体による評価を同一R03内に保持できる。

未評価の場合はNULLとする。評価済みの場合は、１件以上の評価オブジェクトを持つ配列とする。空配列[]は使用しない。

OCA自身による評価は行わず、OCAを評価主体として保存してはならない。

既存の評価結果を上書きしてはならない。

### 4.5 R04. Evaluation

**責務：Session全体および最終成果物に対する人間の最終評価を記録する。**

R04はSessionに対する最終的な人間の評価を保存するレコードである。

個々のModel Interaction、Interpretation、Tool Resultを最終評価対象とするものではない。

#### 保存項目

| 項目 | 内容 |
|---|---|
| `record_id` | R04レコード固有ID |
| `session_id` | 評価対象Session |
| `result` | Pass / Fail |
| `evaluation_criteria_version` | 評価基準のバージョン |
| `evaluated_at` | 評価日時 |
| `evaluator` | User / Administrator |
| `comments` | 評価理由・補足 |

#### evaluator

最終評価を実施した人間の評価主体を示す。

許容値は以下とする。

- User
- Administrator

OCA、LLM、DataCollector、Validator、Dataset Builderは評価主体として認めない。

#### Evaluation Result

人間による最終評価は以下の2種類とする。

| 評価 | 意味 |
|---|---|
| Pass | ユーザーの要求・目的を満たした |
| Fail | ユーザーの要求・目的を満たさなかった |

評価対象はSession全体の成果物一式とする。

成果物、テスト結果、要求・要件の達成状況を踏まえて、最終的にユーザーの要求・目的を満たしたかどうかを判定する。

Sessionの処理状態と評価結果は独立している。Completedであっても、要求を満たさなければFailとなる。

#### R04の生成条件

- 評価未実施の場合はR04を生成しない。
- 評価未実施とFailを混同してはならない。
- 通常のR04は最大1レコードとする。
- R04は最終評価専用であり、中間評価を保存しない。
- R04はSession終了後、ユーザーが最終成果物評価を実施した場合に追加する。
- 最終評価が実施されない場合は、生成済みのR00〜R03のみでRaw Data全体を確定する。
- 最終評価の訂正が必要な場合は、既存R04を変更せず、修正版R04を作成する
- 修正版R04は通常R04の生成数には含めない
- Dataset BuilderおよびValidatorは、修正履歴をたどってLatestのR04を有効な最終評価として扱う

最終評価の有無にかかわらず、Session終了後のRaw Data確定処理は完了できるものとする。

#### 評価対象の範囲

評価では、少なくとも以下の観点を考慮できる構造とする。

- 要求・目的を正しく理解していたか。
- 必要な要件・制約を正しく抽出していたか。
- 適切なToolを選定していたか。
- Toolの選定順序・組み合わせは適切だったか。
- 実装内容は要求に適合しているか。
- 検証は適切に実施されているか。
- 最終成果物は要求された目的を達成しているか。

これらはSession全体の最終判定に用いる評価観点であり、独立した採点項目や複数の最終評価を意味しない。

#### evaluation_criteria_version

評価基準の変更に対応できるよう、`evaluation_criteria_version`を保持する。

評価基準のバージョンはLogical Schema VersionおよびPhysical Schema Versionとは独立して管理する。

## 5. レコード間の関連付け

### 5.1 基本構造

Sessionを共通の親とし、各Rレコードは同じ`session_id`を持つ。

```text
                         Session
                        session_id
                            |
                +-----+-----+-----+-----+
                |     |     |     |     |
                v     v     v     v     v
               R00   R01   R02   R03   R04
             Context Session Model Inter- Evalu-
                      Interaction pretation ation

                     R02 / R03
                    共通時系列リンク
```

R00、R01、R02、R03、R04は`session_id`によって同一Sessionに所属する。

R02、R03は`previous_record_id`によってSession内の時系列を構成する。R03は必要に応じて`source_response_record_id`によって根拠となったR02を参照する。

通常のR04はSession全体に対する最終評価であり、`session_id`によって評価対象Sessionを参照する。修正版R04は、これに加えて`correction_of_record_id`によって直接の修正元R04を参照する。

### 5.2 関連付けの一覧

| レコード | 関連付けに使用するID | 関係 |
|---|---|---|
| R00 | `session_id` | Sessionの共通管理情報・修正関係 |
| R01 | `session_id` | Sessionの状態管理・修正関係 |
| R02 | `session_id`, `previous_record_id` | 所属Session・通常処理順序・修正関係 |
| R03 | `session_id`, `previous_record_id`, `source_response_record_id` | 所属Session・通常処理順序・解釈根拠・修正関係 |
| R00〜R04 | `correction_of_record_id` | 修正元レコードとの修正関係・修正関係 |
| R04 | `session_id` | 評価対象Session・修正関係 |

通常レコードでは`correction_of_record_id = null`、修正版では修正版元IDとする。

#### 修正版レコードの関連付け

`correction_of_record_id`は、修正版レコードが直接修正する対象となるレコードのIDを示す。

R00〜R04のすべてのレコード種別について、修正版レコードの作成を許容する。

修正版レコードには以下のルールを適用する。

- 通常レコードには本項目を通常はNULL、省略禁止。
- 修正版レコードでは必須とする。
- 参照先は実在すること。
- 参照先と修正版のレコード種別は一致すること。
- 参照先と修正版は同一Sessionに属すること。
- 自身を修正元として参照してはならない。
- 修正元への参照関係に循環を作ってはならない。
- 修正版は新しい`record_id`を持つ独立したRaw Dataレコードとする。
- 修正元レコードは削除・上書きせず、Raw Data上に保持する。

修正元レコード1件に対して、直接の修正版レコードは最大1件とする。同一の修正元から複数の修正版を作成する分岐は禁止する。

修正版をさらに修正する場合は、直前の修正版を新たな修正元として指定する。修正履歴は以下のような線形構造とする。

```text
A → B → C

A：最初の通常レコード
B：Aを修正したレコード
C：Bを修正したレコード
```

この構造では、各レコードは直接の修正元を1つだけ持ち、修正元から直接派生する修正版も最大1件となる。

修正履歴をたどることで、Latestの修正版を一意に特定できなければならない。

修正版は通常のR02/R03処理順序チェーンの構成要素ではない。通常の処理順序はprevious_record_idによって管理し、修正版と修正元の関係はcorrection_of_record_idによって管理する。

#### previous_record_id

`previous_record_id`はR02またはR03のいずれかの直前レコードを参照する。

Session内で最初のR02/R03レコードではNULLとする。

#### source_response_record_id

`source_response_record_id`はR02のrecord_idを参照する。R02以外のレコードを参照してはならない。

#### Session ID

R00とR01を関連付けるための`pre_session_id`などの専用IDは定義しない。Session IDはすべてのRレコードで共通とする。

#### correction_of_record_id

`correction_of_record_id`は、修正版レコードが直接修正する対象となるレコードのIDを示す。

適用対象、参照整合性、修正数の制限、線形履歴のルールは「修正版レコードの関連付け」で定義した内容に従う。

### 5.3 Session ContextとModel Interactionの責務分離

R00とR02は同じSession IDを持つが、記録対象となる処理段階および情報の性質が異なる。

| レコード | 記録対象 |
|---|---|
| R00 | 依頼受付から要件・目的の確定までの対話、Confirmed Prompt、共通メタデータ |
| R02 | Session成立後のLLM入力、LLM応答、Tool実行結果を含む相互作用履歴 |

#### R00の責務

- Session成立前の対話履歴を保持する。
- Confirmed Promptを保持する。
- Session共通のメタデータを保持する。
- Session成立後のLLM相互作用履歴は保持しない。

#### R02の責務

- Session成立後のLLM入力を保持する。
- LLMが生成した応答を保持する。
- Tool実行結果およびLLMへ返された情報を保持する。
- Session成立前の対話を重複して保持しない。

R00のConfirmed PromptはSessionの確定入力条件である。R02はその後のLLM相互作用履歴であり、R00と同じ情報を重複して保持するものではない。

## 6. Dataset Builder

Dataset Builderは、Raw Dataから目的に応じたTraining Recordを生成する機能である。

SQLのSELECTやJOINに近い考え方で、IDを使って関連レコードを取得し、必要な情報を抽出・再構成する。

ただし、単純なデータ抽出に限定せず、以下の処理を担当する。

1. 対象SessionおよびRecordの選択
2. 修正版レコード群の取得
3. `correction_of_record_id`による修正関係の解決
4. 修正履歴ごとのLatest有効版の特定
5. 通常のR02/R03処理順序チェーンの走査
6. 通常チェーン上の修正元レコードを有効な修正版に置換
7. IDによる関連レコードの取得
8. 必要項目の抽出
9. データの整形・変換
10. 学習用レコードの生成
11. データ品質の検証
12. Training Datasetへの出力

### 修正版レコードの処理

Dataset Builderは、通常のR02/R03処理順序チェーンを走査する前に、対象Session内の修正版レコード群を取得し、修正関係を解決する。

`correction_of_record_id`をたどり、修正履歴ごとにLatestの有効版を特定する。

その後、通常のR02/R03処理順序チェーンを走査する。

通常チェーン上のレコードが修正元に該当する場合は、修正元の代わりにLatestの有効な修正版を出力する。

修正版レコード自体は通常チェーンの走査対象に含めない。修正版の生成日時やRaw Data上の追記位置によって、通常チェーンの順序を変更してはならない。

修正元と有効な修正版を同一Datasetに重複採用してはならない。

修正版の採用可否は通常のDataset Selection Criteriaに従って判断する。修正版であることだけを理由に無条件で採用してはならない。

修正履歴の参照関係に異常がある場合、該当する修正版系列を正常な学習対象として扱ってはならない。

### 6.1 学習目的の例

| Dataset | 学習対象 | 主な入力・出力 |
|---|---|---|
| Dataset A | 依頼解釈 | Confirmed Prompt → Requirements / Tasks |
| Dataset B | Tool選定 | Requirements → Tool Selection / Sequence |
| Dataset C | Tool引数構築 | Tool Selection → Arguments |
| Dataset D | エージェント全体 | Confirmed Prompt → Model Interaction / Interpretation / Final Evaluation (R04) |
| Dataset E | 依頼明確化 | Ambiguous Request → Clarification Interaction / Confirmed Prompt |

#### 共通方針

同一のRaw Dataから複数種類のDatasetを生成できること。

学習目的に応じて必要なレコードだけを抽出し、Training Recordとして再構成する。Raw Data自体は変更しない。

#### Dataset A：依頼解釈

R00のConfirmed Promptを入力とし、R03のRequirementsおよびTasksを教師データとして利用する。

#### Dataset B：Tool選定

R03のRequirementsおよびTasksを文脈情報として利用し、R02の`response.tool_calls`からLLMが生成したTool選択要求および呼び出し順序を取得できる。

R02の`response.tool_calls`はLLMが生成した要求を示すものであり、Toolの実行成功や実際の実行完了を保証するものではない。

#### Dataset C：Tool引数構築

R02の`response.tool_calls`からLLMが生成したTool名および引数を取得する。

これらはLLMが生成したTool呼び出し要求の情報であり、Dispatcherによる受理・実行後の情報やToolの実行結果を示すものではない。

#### Dataset D：エージェント全体

R00のConfirmed Promptを起点として、R02のModel Interaction、R03のInterpretation、およびR04の最終評価を関連付けて利用する。

R04が存在しないSessionについては、最終評価が未実施であることを区別し、Failとして扱わない。

#### Dataset E：依頼明確化

R00のinitial_requestおよびpre_session_interactionsを利用し、曖昧な依頼からConfirmed Promptを確定するまでの対話を学習対象とする。

### 6.2 学習データの採用条件

Raw Dataが存在することや、Sessionが正常終了したことだけを理由に、学習データとして採用してはならない。

Dataset Builderは、学習用レコードの生成時に、少なくとも以下を考慮できる構造とする。

- Sessionの成立有無
- Sessionの処理状態
- Evaluationの有無
- 人間による中間評価および最終評価
- データ品質検証の結果
- 対象とする学習目的

Sessionが異常終了または中断した場合、そのSessionを自動的に学習用負例として採用しない。Sessionの失敗と、成果物が要求を満たしていないことは別の概念である。

学習データとしての採用可否は、データ品質の検証結果および学習目的への適合性を基にDataset Builderが判定する。

評価情報を採用条件として利用する場合、その評価主体はUserまたはAdministratorに限定する。

OCA自身の評価結果を学習データの評価情報として利用してはならない。

Session成立前の対話も、学習目的に適合し、品質が確認できる場合は採用可能とする。

#### Learning Mode

Learning Dataの収集対象はSession開始時に選択されたLearning Modeに従う。

- Noneの場合、Raw Dataを生成しない。
- ResultOnlyの場合、中間評価フィールドはNULLとし、最終成果物に対する評価を収集する。
- Allの場合、中間段階の評価を該当するR02またはR03に保存し、最終成果物に対する評価をR04に保存する。

## 7. データ管理上の原則

### 7.1 Raw Dataの保護

Raw Dataは原則として生成後変更不可とする。

#### Raw Dataの確定

- R00はSession受付時にメモリ上で初期化し、Session終了時に確定・保存する。
- R01はSession開始時にメモリ上で初期化し、Session終了時に確定・保存する。
- R02はLLM応答受信時に初期版を保存し、Tool結果確定時に修正版を保存する。R03はInterpretation生成時に初期版を保存する。保存後の中間評価追加は修正版作成によって行う。
- R04は最終評価が実施された場合のみ追加する。
- R04が存在しない場合もRaw Data全体を確定できる。

#### 確定後の変更

通常の修正・訂正・内容更新では、既存Raw Dataを変更してはならない。

修正が必要な場合は、新しい修正版レコードを作成し、`correction_of_record_id`によって修正元を一意に識別する。

ただし、機密情報の削除処理に限り、既存Raw Dataの変更を許可する。

この例外は機密情報の削除・マスキングに限定し、通常の修正には適用しない。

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

| Version | 管理対象 |
|---|---|
| Document Version | 本仕様書の文書変更 |
| Logical Schema Version | レコードの種類・責務・関連付けなど論理構造 |
| Physical Schema Version | 保存形式、項目型、必須条件、制約など物理構造 |
| Evaluation Criteria Version | 人間による評価基準 |

Document Versionは本仕様書の文書変更を管理する。

Logical Schema Versionはレコードの種類・責務・関連付けなど論理構造の変更を管理する。

Physical Schema Versionは実際の保存形式、項目型、必須条件、制約など物理構造の変更を管理する。

Evaluation Criteria Versionは評価基準の変更を管理する。

### 7.4 IDの一意性

各Raw Dataレコードは一意な`record_id`を持つ。すべてのレコードは共通の`session_id`を保持する。

R02、R03は`previous_record_id`によってSession内の発生順序を復元する。

R03は必要に応じて`source_response_record_id`によって根拠となったR02を参照する。

レコード間の関連付けはIDによって行い、配列内の位置やファイル内の行番号だけに依存しない。

データ収集システムが発行する内部IDと、外部APIなどが発行するIDは区別する。

### 7.5 Session開始時の実行環境とGit Baseline

Sessionの実行環境情報は、R00〜R04のすべてに共通項目として保持する。

環境情報の具体的な構造および保存対象は、共通項目の定義に従う。

#### Git Working TreeのClean確認

Git Working TreeのClean確認は、Learning ModeにかかわらずSession開始の必須条件とする。

- 未Commit変更が存在する場合は、ユーザーにWorking TreeをCleanにするよう要求する。
- Clean確認が成功するまでSessionを成立させてはならない。
- Clean確認に失敗した場合は、同一Session IDを維持したままClean確認の成功を待つ。
- ユーザーが処理を中断または終了した場合はInterruptedとする。

#### Baseline Commit SHA

Git Baseline Commit SHAは、Learning ModeがNone以外であり、Clean確認が成功した後に取得したGit HEADを記録する。

- Clean確認前のGit HEADをBaselineとして採用してはならない。
- Baseline Commit SHAはR01に保存する。
- Learning ModeがNoneの場合はLearning Dataを収集しないため、Git HEADの取得およびBaseline情報の保存を行わない。
- Clean確認に失敗した場合はBaselineを取得しない。

#### 終了時の復元

Completed以外の終了状態では、Learning ModeがNone以外であり、Baseline Commit SHAが確定している場合に限り、記録されたBaseline Commitへ復元する。

Baseline Commit SHAが未確定の場合は復元処理を実行してはならない。

特にClean確認失敗後にSessionがInterruptedとなった場合は、ユーザーの既存変更を保護するため復元しない。

Learning ModeがNoneの場合は、本仕様に基づくBaseline情報の保存および復元管理を行わない。必要な復元はユーザーが手動で行う。

復元対象の詳細と実装上の例外はRuntime仕様で定義する。

### 7.6 Recovery用Session State

RecoveryのためのSession情報は、Raw Dataとは別に永続化する。

Session StateはRaw Dataではなく、Session LifecycleおよびRecoveryの管理情報として扱う。

#### 基本方針

- Session受付時にSession Stateを作成する。
- Sessionの処理状態を更新する。
- Session終了時に終了状態を反映する。
- 次回起動時に未完了Sessionを検出できるようにする。
- Raw Dataの確定・保存方針とは独立して管理する。
- Session StateをRaw Dataの代替として扱わない。
- Session StateはGitの追跡対象外とする。

Session Stateの具体的なフィールド、永続化タイミング、Recovery時の処理順序は実装仕様で定義する。

#### R00の未保存データとRecovery

R00はSession受付時にメモリ上で初期化し、Session終了時に確定・保存する。

Session終了前にプロセスが異常終了した場合、未保存のR00データは失われることを許容する。

- Recovery用Session StateにはR00の途中経過を保存しない。
- Recovery用Session Stateを利用してR00を復元してはならない。
- R00の未保存データ消失はRecoveryの失敗とは扱わない。
- Recoveryは既に保存されたRaw DataおよびSession Stateを対象とする。
- R00が存在しない場合、Recovery処理によってR00を推測・再構成してはならない。

Recovery用Session StateはSession Lifecycleの復旧管理に使用し、R00の内容を保全する目的では使用しない。

### 7.7 Git追跡対象外データ

Raw DataはGitの追跡対象外とする。

以下の実行時データもGitの追跡対象外とする。

- Raw Data
- Quarantine Data
- Recovery用Session State
- Validation Report
- Privacy Report
- Selection Report
- 生成済みTraining Dataset

`.gitignore`に除外設定を追加するだけでなく、既存ファイルがGitで追跡されていないことも確認する。

## 8. Schema Versionの管理

本書では、以下の3種類のVersionを区別する。

| Version | 管理対象 |
|---|---|
| Document Version | 本仕様書そのものの変更履歴 |
| Logical Schema Version | レコードの種類・責務・関連付けなど論理データモデル |
| Physical Schema Version | 保存形式、項目型、必須条件、制約など物理データ構造 |

Document VersionとLogical Schema Versionは同じ番号になるとは限らない。

- 文書上の説明や誤記の修正のみであれば、Document Versionだけを変更できる。
- 論理データモデルに変更があれば、Logical Schema Versionを変更する。
- 物理構造の変更はPhysical Schema Versionで管理する。

Physical Schema Versionは保存形式・型・制約を確定する工程で管理する。本仕様の段階では未確定であり、`TBD`とする。

R00〜R04の各レコードには、当該レコードが準拠するLogical Schema VersionおよびPhysical Schema Versionを保持する。

## 9. 実装に向けた詳細化事項

D01〜D12の基本設計は合意済みである。

今後は以下を具体化し、実装可能な仕様に落とし込む。

- R00〜R04の全フィールドの物理構造
- JSON Schema Draft 2020-12の詳細定義
- intermediate_evaluationの評価オブジェクト構造
- correction_of_record_idの参照制約
- Validatorの具体的な検証条件
- Privacy Filterの検出・マスキングルール
- Recovery用Session Stateの構造とRecovery処理
- ID発行・JSONL書き込み・Recoveryの複数プロセス制御
- Dataset Selection Criteriaの定義形式
- Dataset Builderの出力形式およびVersion管理

これらは基本設計の再検討ではなく、合意済み方針を実装可能な詳細仕様へ展開する工程である。

### 実装時へのValidatorへの反映

実装時のValidatorへの反映
今回の変更は文書だけで終わらせず、ValidatorとDataset Builderの実装要件にも反映させる必要があります。
対象	必要な検証・処理
Reference Validator	correction_of_record_idの参照先存在・同一Session・同種レコード・自己参照・循環参照を検証
Semantic Validator	修正版と通常レコードの関連付けの整合性を検証
Dataset Validator	修正元と有効な修正版が同一Datasetに重複採用されていないことを検証
Dataset Builder	修正元を除外し、有効な修正版を代替候補として扱う
Recovery Manager	R00の未保存データを復元対象に含めない
Test Suite	修正元・修正版・多段修正・循環参照・R00消失をテスト
特に、以下のテストは必須です。

```text
修正元 A
  |
  +-- 修正版 B
        |
        +-- 修正版 C

Raw Data:
  A, B, C

通常の学習対象:
  C
```

AとBはRaw Dataに残るが、通常の学習対象には採用しない。


ただし、これはCが通常のSelection Criteriaを満たす場合です。修正版だからといって、無条件に採用するわけではありません。

## 10. バージョン履歴

| Version | Status | Description |
|---|---|---|
| 1.0 | Superseded | 基本レコード構造、責務、関連付け、Dataset Builderの基本方針を定義 |
| 1.1 | Superseded | Interpretationの責務、Tool Sequence、Sessionの単位と関連付け、失敗データの扱い、Schema Versionの意味を明確化 |
| 1.2 | Superseded | Sessionを依頼から最終応答までの処理ライフサイクル全体として再定義。追加情報の要求・回答を同一Session内で扱う構造に変更 |
| 1.3 | Superseded | Session成立条件を要件・目的が確定したプロンプトの成立時点に変更。Session成立前の対話を独立したRaw Dataとして保存する構造を追加。Tool実行基盤上の失敗試行を記録対象から除外 |
| 1.4 | Superseded | Session IDを依頼受付時点で発行し、すべてのRレコードで共通利用する構造に変更。R00をSession Contextとして再定義し、共通メタデータを集約。R00とR01の親子関係およびpre_session_idを廃止。Session状態をCompleted / AbnormalEnded / Interruptedに整理。Session状態と成果物の要求達成度を独立した評価軸として定義。Toolの実行成否を学習対象から除外し、Tool Callと評価レコードの責務を整理 |
| 1.5 | Superseded | LLMおよびRuntime環境情報の統合、Session中のRaw Data更新と終了後の確定、R02・R04共通Sequence、レコード固有IDと複数レコード対応、Tool Resultの削除、最終評価の二値化、Learning Mode（None / ResultOnly / All）の追加、Git Baseline Commitおよび異常終了・中断時の復元方針を定義 |
| 1.5.1 | Superseded | LLM通信ログ全体の保存を廃止し、Session成立後にLLMが生成した全応答内容をR02 Model Responseとして保存する構造に変更。入力プロンプトと共通メタデータをR00へ集約。R03 InterpretationおよびR04 Tool Callを維持し、R02〜R04の時系列リンクと応答参照を定義。中間評価をR01〜R04の各該当レコードにNULL許容で保持し、R05をSession最終評価専用として整理。Learning Mode、Session成立後のTool選択、異常終了・中断時のBaseline復元、Schema Version管理および設計工程一覧を整合化 |
| 1.6 | Superseded | Raw Dataの確定を二段階に変更し、Session終了時にR00〜R03を確定、最終評価後にR04を追加して全体を確定する構造に変更。中間評価を1レコードにつき最大1回とし、既存レコードの上書きを禁止。R01のSession実行中statusをNULLと定義。Session開始前のGit Working Tree Clean確認を明記。R02の応答フィールドをOllama APIのcontent / tool_calls / thinkingに合わせて再定義。旧R04 Tool CallをR03 Interpretationに統合し、旧R05 EvaluationをR04へ繰り上げ。TaskおよびToolの実行順序は確定したシーケンスに従うことを明記。NoneではLearning Dataを収集せず、復元はユーザーが手動で行う方針を反映 |
| 1.6.1 | Superseded | R02とR03のTool Calling情報の重複を解消し、Tool Calling要求をR02のtool_callsに一本化。R03のtool_callingを削除。R01の中間評価を削除。Git Working TreeのClean確認をSession開始の必須条件として明確化し、Clean確認成功後のGit HEADのみをBaselineとして採用する定義に変更。Clean確認失敗時はSessionを開始せず、Baseline取得・復元を行わない方針を追加。最終評価未実施の場合もR00〜R03のみでRaw Data全体を確定できるよう修正 |
| 1.6.2 | Superseded | Git Working TreeのClean確認失敗時も同一Session IDを維持して待機するSession Lifecycleを定義。Clean確認待機中に中断した場合のSession状態をInterruptedとし、Baseline未確定時の復元を禁止。Learning Mode NoneではGit HEADの取得も行わない方針を明確化。3.4のSession Lifecycleを全工程にわたるフローとして再構成。R03からTool Calling情報の責務を除外し、R02 tool_callsとの責務分担を明確化。Dataset B/CにおけるTool SelectionおよびTool Argumentsのデータソースを明確化 |
| 1.6.3 | Superseded | LLMが判断材料として利用する入力情報およびToolResultを含むメッセージ履歴をRaw Dataの保存対象として定義。Session内の発生順序およびメッセージ間の関連付けを保持する方針を追加。Tool Calling要求と確定済み計画の不一致を、計画自体の変更と区別するようSession Lifecycleを明確化。R02/R03の個別評価と相互整合性の最終評価を区別 |
| 1.7 | Draft | R00とR02の保存責務を再整理し、R02をSession成立後のLLM入力・応答・Tool実行結果を保持するModel Interactionとして再定義。LLMが判断材料として利用するmessagesおよびTool定義を保存対象に追加。R02/R03の時系列・関連付けを維持しながら、各レコードの説明構造を再編。Tool Calling要求と確定済み計画の不一致時の実行制御はRuntime仕様に委ねることを明記。各章の説明・重複・見出し構造を整理 |
| 1.8 | Draft | D01〜D12の合意内容に基づき、全R00〜R04への共通項目保持を明確化。R00およびR01のRaw Data保存タイミングをSession終了時に統一。Recovery用Session Stateの永続化を追加。Session終了状態をCompleted / AbnormalEnded / Interruptedに統一。評価主体をUser / Administratorに限定し、OCAによる評価を全面削除。中間評価を複数評価主体に対応する配列構造へ変更。修正版レコードにのみcorrection_of_record_idを追加。Raw Dataの変更例外を機密情報削除に限定。Raw Dataおよび実行時データのGit追跡除外を明確化。 |

---

**本書はOCA Learning Data Betaにおける論理データモデルの基礎仕様である。個々のフィールドの厳密な型・必須条件・詳細な制約、および物理保存形式は後続の設計工程で確定する。**