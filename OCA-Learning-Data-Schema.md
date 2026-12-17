# OCA Learning Data Beta

# Data Schema Specification

- **Document Version:** 1.6
- **Logical Schema Version:** 1.6
- **Physical Schema Version:** TBD
- **Status:** Draft
- **Project:** OCA Learning Data Beta
- **Previous Version:** 1.5.1
- **Purpose:**
  OCAの実行過程と成果物を構造化して記録し、人間による評価・検証を通じて、将来の教師あり学習およびモデル品質改善に再利用可能なデータセットを継続的に構築する。

------------------------------------------------------------------------

## 1. 目的

本仕様は、OCA（Ollama Coding Agent）の実行過程、LLMが生成した応答、Tool Callingに関する情報、成果物および人間による評価を収集・保存するための論理データモデルを定義する。

収集したRaw Dataは、人間による評価・検証を経て、将来的なSFT（Supervised Fine-Tuning）やLoRAなどの学習に利用する。

本仕様ではRaw Dataと学習用データセットを分離し、同じRaw Dataから異なる学習目的に応じたTraining Datasetを生成できる構造とする。

Sessionの成立・不成立、正常終了・異常終了・中断は、データの保存可否とは別に管理する。ただし、Learning ModeがNoneの場合はRaw Dataを収集しない。

Sessionの失敗や中断を自動的に学習用負例として扱ってはならない。

## 2. 基本設計方針

### 2.1 Raw DataとTraining Datasetの分離

以下の3種類を区別する。

| データ | 役割 |
|---|---|
| Raw Data | OCAの処理過程、LLM生成応答、Tool Calling、関連する対話および評価を記録する原本データ |
| Training Record | 特定の学習目的に合わせてRaw Dataから生成するレコード |
| Training Dataset | 学習対象として選別・検証されたTraining Recordの集合 |

Raw DataはSessionの処理中に生成・更新・上書きされる。

Session終了時にR00〜R03のRaw Dataを確定する。その後、最終成果物評価を実施した場合はR04を追加し、Raw Data全体を確定する。

R04の追加後は、Raw Data全体を原則として変更しない。

Training RecordはDataset BuilderによってRaw Dataから生成する。Training Recordの生成・変換によってRaw Dataを変更してはならない。

### 2.2 Sessionを中心としたレコード管理

Sessionはデータ管理上の共通単位である。

Session IDはユーザーから依頼を受け付けた時点で発行する。要件・目的が確定してSessionが成立するかどうかは、その後の処理によって決まる。

したがって、Sessionの成立前後にかかわらず、同一のSession IDを使用する。

すべてのRaw Dataレコードは`session_id`を保持し、どのSessionに属するデータなのかを識別できるようにする。

各RレコードはSessionを共通の親とする子レコードであり、R00とR01のようなレコード間に親子関係を定義しない。レコード間の参照が必要な場合は、各レコードが持つ個別IDを利用する。

### 2.3 拡張性

収集項目・評価項目・学習関連パラメータは、データ収集期間中に追加できる設計とする。

既存項目の意味は変更しない。意味が異なる項目が必要になった場合は、新しい項目として追加する。

項目の非採用は許容するが、Raw Dataから物理削除しないことを原則とする。ただし、保持禁止情報や誤って保存された情報など、削除が必要な場合はこの原則の例外とする。

過去データの意味が、後から追加された項目によって変わらないようにする。

### 2.4 評価データの独立性

人間による評価情報は、OCAの生成・実行履歴と区別して管理する。

1つのSessionに対する最終評価は最大1つとする。評価対象は、Session全体の処理によって生成された成果物一式である。

最終評価では、ユーザーの要求・目的が達成されたかどうかを判定する。

中間段階におけるユーザー評価は、Learning Modeに応じて取得し、評価対象となったR01〜R03の該当レコードに保持する。中間評価とSession全体の最終評価は別の概念である。

中間評価は1レコードにつき最大1回とする。評価済みレコードの内容を修正する場合は、既存レコードを上書きせず、新しいレコードを作成する。

### 2.5 Sessionの失敗と学習データの区別

Sessionの正常終了・異常終了・中断は、処理ライフサイクルの状態を示す。これらの状態だけで学習データとしての採否を決定しない。

特に、Sessionの異常終了や中断を、そのままOCAの学習用負例として扱わない。

OCAの能力を評価するための中心的な情報は、Session終了後の成果物が要求された目的・要件を達成しているかどうかである。

Learning Dataの収集有無および収集する評価情報の範囲は、Session開始時に選択されたLearning Modeに従う。

- `None`：Learning Dataを収集しない。
- `ResultOnly`：中間評価をユーザーに求めず、最終成果物の評価のみ取得する。中間評価フィールドはNULLとする。
- `All`：中間段階および最終成果物について、ユーザーに評価を求める。

ResultOnlyにおいて処理を継続することは、中間判断をユーザーが承認したことを意味しない。

### 2.6 Session成立前データの保持

Session成立前の依頼明確化・追加情報取得の過程も、Learning ModeがNone以外の場合はRaw Dataとして保存する。

要件・目的を確定できずSessionが成立しなかった場合も、Session IDを持つ管理単位として記録する。

Sessionの成立有無によってSession IDや共通メタデータの扱いを変更しない。

Session成立前のユーザー入力・OCA応答はR00に保存する。Session成立後にLLMが生成した応答はR02に保存する。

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

Session IDは依頼受付時点で発行するため、Session不成立の場合もIDは存在する。

Session成立前の対話とSession成立後の処理は、同一のSession IDで管理する。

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
| ToolCalling Task | 確定した要求・目的を達成するために設計されたTool実行計画 |
| Model Response | Session成立後にLLMが生成した応答内容 |

Confirmed PromptはR00のSessionメタデータとして保存する。Session成立後にLLMへ送信する各リクエストの全文、messages、Tool定義、モデルパラメータ等はLearning Dataに保存しない。

### 3.4 Session内の処理ライフサイクル

```text
[ユーザーから依頼を受領]
          |
          v
[Learning Modeを選択]
          |
          v
[Session IDを発行]
          |
          v
[Git Working TreeのClean確認]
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
          [R00〜R03の確定]
                   |
                   v
            [最終成果物評価]
                   |
                   v
             [R04の追加]
                   |
                   v
           [Raw Data全体の確定]