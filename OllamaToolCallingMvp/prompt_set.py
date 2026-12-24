
import sys
from pathlib import Path


# 書き込み先
TARGET = Path(
    "C:/Users/Asahi/Development/OllamaToolCallingTest/"
    "OllamaToolCallingMvp/data/prompt.txt"
)


def main() -> None:
    # 標準入力からUTF-8のバイト列を取得
    raw = sys.stdin.buffer.read()

    # UTF-8としてデコード
    data = raw.decode("utf-8", errors="strict")

    # 親ディレクトリが存在しない場合に備える
    TARGET.parent.mkdir(parents=True, exist_ok=True)

    # UTF-8で上書き保存
    TARGET.write_text(data, encoding="utf-8")


if __name__ == "__main__":
    main()
