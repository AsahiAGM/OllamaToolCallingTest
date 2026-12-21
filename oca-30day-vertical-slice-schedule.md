# OCA 30日スケジュール ― 一つのSessionを通す縦の線

期間: 2026年12月21日（月）〜2027年1月19日（火）

## 30日後の完成条件

これだけが完成していれば成功とする。

1. OCAに小さなファイル編集を一つ実行させる
2. そのSessionをR00〜R04としてJSONLに保存する
3. Validatorを通し、結果をValidation Reportに残す
4. Dataset Builderで学習用データ1本（messages + tools形式）に変換する
5. READMEと短いデモで、第三者が流れを理解できる

## 30日間やらないこと

- Recoveryの完全実装
- Privacy Filterの完全実装
- Dataset A〜Eすべての実装
- 未定義の内部構造をめぐる新しい設計検討
- ChatGPTやClaudeに勝つことを目標にすること

未定義の内部構造（environment、R02のrequest/response/tool results、R03各配列の要素、中間評価scoresなど）は、最小限の形を決めて実装し、足りない部分は未確認事項として記録する。設計を広げない。

## 毎日の軸

- 開発: その日の完成条件を一つだけ決め、終わったら止める
- 勉強: 開発で詰まった概念だけを調べる。先回りの勉強はしない
- 記録: その日できたことを1行だけ残す。できなかった日も1行残す

## 第1週（12月21日〜12月27日）: 保存できる形にする

目標: ダミーでもよいので、R00〜R04がJSONLに並ぶ。

- Day 1-2: raw_data.schema.jsonの最小版を確定する（共通項目、R00〜R04の必須項目、NULL条件）
- Day 3-4: id_generator（UUIDv7）とrecord_factoryを実装する
- Day 5-6: data_collectorで1レコード1行のJSONL追記を実装する
- Day 7: ダミーSessionを1件保存して読み戻す。週の振り返りを1行書く

Day1:完了
Day2:完了
Day3:完了
Day4:完了
Day5:完了
Day6:完了
Day7:完了

勉強の軸: JSON Schemaの書き方、UUIDv7、Pythonのファイル追記と例外処理。

## 第2週（12月28日〜1月3日）: Validatorを通す

目標: 保存したSessionが正しいかどうかを機械が判定できる。

- Day 8-9: schema_validator（L1: 形式検査）
- Day 10-11: reference_validator（L2: previous_record_idとcorrection_of_record_idの参照検査）
- Day 12-13: lifecycle_validator（L3の最小版: R00〜R04の生成数と順序）
- Day 14: validation_reportを出力し、わざと壊したデータで失敗を確認する



勉強の軸: バリデーションの考え方、テストの書き方（pytest）。

## 第3週（1月4日〜1月10日）: 本物のSessionを記録する

目標: OCAの実際の実行が学習データになる。

- Day 15-16: session_managerの最小版（開始、終了、Completed記録）
- Day 17-18: OCAの実行経路にdata_collectorを接続し、R02（request/response/tool results）を保存する
- Day 19-20: evaluation_managerの最小版（R04のPass/Fail記録）
- Day 21: 小さなファイル編集をOCAにやらせ、R00〜R04が揃ったSessionを1件作る

勉強の軸: Tool Callingのメッセージ形式、ログ設計。

## 第4週（1月11日〜1月17日）: 学習データに変換する

目標: Raw Dataから学習用データ1本が出る。

- Day 22-23: selection_criteriaの最小版（R04がPassのSessionだけ採用）
- Day 24-25: dataset_builderでmessages + tools形式へ変換する
- Day 26-27: dataset_manifestとselection_reportを出力する
- Day 28: 変換結果を目で確認し、形式の間違いを直す

勉強の軸: ファインチューニング用JSONLの形式、argumentsの文字列/オブジェクト問題。

## 最終2日（1月18日〜1月19日）: 見せられる形にする

- Day 29: READMEに「何ができるか、どう動かすか、既知の制限」を書く
- Day 30: デモを1回通しで実行し、結果を記録する。次の30日でやることを1つだけ決める

## 止まったときの規則

- 設計で悩んだら、その日のうちに最小の形を決めて進む。決めた理由を1行残す
- 2日続けて止まったら、範囲を半分に切る。期限は延ばさない
- 遊んだ日、眠れなかった日は失敗ではない。次の日に完成条件を一つだけ置き直す
- 週に1日は休んでよい。休んだ日はスケジュールに数えないのではなく、数えたうえで休む
