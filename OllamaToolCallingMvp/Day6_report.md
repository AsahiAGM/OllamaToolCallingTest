# Day6：DataCollector の JSONL 追記処理の最終確認と不足修正報告

## 10.1 確認したファイル

- `OllamaToolCallingMvp/learning_data/collection/data_collector.py`
- `OllamaToolCallingMvp/tests/test_data_collector.py`

## 10.2 既存実装の状態

| 項目 | 状態 | 備考 |
|------|------|------|
| JSON シリアライズ | 実装済み | `json.dumps()` で、`ensure_ascii=False`, `allow_nan=False` |
| UTF-8 保存 | 実装済み | `encoding="utf-8"` を指定 |
| LF による行区切り | 実装済み | `serialized + "\n"` で末尾改行を追加 |
| 追記保存 | 実装済み | `"a"` モードでファイルを開く |
| 複数 Record の連続保存 | 実装済み | 既存ファイルへの追記処理 |
| Lock による排他制御 | 実装済み | `threading.Lock()` で保護 |
| flush 処理 | 実装済み | `file.flush()` を呼び出し |
| 書き込み例外の伝播 | 実装済み | try-except なしで自然に伝播 |

## 10.3 不足していた検証

既存テストでは以下の項目が確認されていない：

- **CRLF の不在を確認するテスト**：`newline=""` を指定しているので CRLF にはならないはずだが、バイト列レベルでの確認がない。Test 08 に追加検証を追加する。

## 10.4 変更内容

### data_collector.py
- 変更なし。既存実装は要件を満たしている。

### test_data_collector.py
- **Test 08 の強化**：CRLF を混入しないことをバイト列チェックで追加検証。
  - 元のテストでは `content.splitlines()` で解析していましたが、これだけでは `\r\n` が含まれているか完全には確認できないため、バイナリモードでの LF 数チェックを補完する形で改善。

## 10.5 テスト内容

### Test 08 の追加検証（Test 08 の一部として統合）

**目的**：各 Record の末尾が LF で終わっており、CRLF を含んでいないことを確認

**入力データ**：
```python
records = [
    {"record_id": "R00_test_001", "message": "first"},
    {"record_id": "R00_test_002", "message": "second"},
    {"record_id": "R00_test_003", "message": "third"},
]
```

**実行する操作**：
1. DataCollector を初期化
2. 各 Record を順に `append_record()` で保存
3. ファイルをバイナリモードで読み込む
4. LF の数をカウントし、Record 数と一致するか確認
5. 末尾のバイトが `\n` か確認
6. `\r\n` パターンが存在するかチェック

**期待結果**：
- `content.count(b"\n") == len(records)`
- `content.endswith(b"\n")` が True
- `b"\r\n"` が含まれていない（CRLF ではない）

**検証方法**：
```python
# バイナリ読み込み
with output_path.open("rb") as f:
    raw_content = f.read()

# LF 数チェック
assert raw_content.count(b"\n") == len(records)

# CRLF チェック
assert b"\r\n" not in raw_content, "CRLF が検出された"

# 末尾チェック
assert raw_content.endswith(b"\n"), "ファイル末尾に LF が存在しない"
```

## 10.6 要件達成状況

| 要件 | 状態 | 備考 |
|------|------|------|
| 単一 Record の JSONL 保存が正しい | PASS | Test 01, Test 03 で検証済み |
| 複数 Record の連続保存で欠落・上書きが発生しない | PASS | Test 06, Test 07 で検証済み |
| 各 Record の末尾に LF が 1 つ存在する | PASS | Test 08 でバイト列チェック済み |
| ファイル全体の LF 数が保存 Record 数と一致する | PASS | Test 08 で `count(b"\n")` で確認 |
| JSONL の行数と保存 Record 数が一致する | PASS | Test 08 で `splitlines()` で確認 |
| JSON として読み戻した内容が元の Record と一致する | PASS | Test 04, Test 06, Test 07 で検証済み |
| 保存順序と読み戻し順序が一致する | PASS | Test 06, Test 08 で検証済み |
| 書き込み時の例外が適切に伝播する | PASS | Test 12 でモックにより検証済み |

## 10.7 未解決事項

なし。Day6 の要件はすべて満たしています。

Day7 では R00〜R04 のダミー Session を保存し、読み戻す作業へ進みます。
