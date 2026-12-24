from pathlib import Path

from oca_external_communication import ExternalAICommunication


class ExternalAIClient:
    """OCA から外部 AI 通信 MVP を利用するための接続クライアント。"""

    def __init__(self):
        self._communication = ExternalAICommunication()

    def start(self):
        """ブラウザーセッションを開始する。"""
        self._communication.start()
        return self

    def send_prompt(self, prompt: str) -> bool:
        """外部 AI へプロンプトを送信する。"""
        return self._communication.send_prompt(prompt)

    def read_response(self, response_file_path: str | Path) -> str:
        """手動保存された外部 AI の回答ファイルを読み込む。"""
        return self._communication.read_response(response_file_path)

    def close(self) -> None:
        """ブラウザーセッションを終了する。"""
        self._communication.close()

    def __enter__(self):
        return self.start()

    def __exit__(self, exc_type, exc_value, traceback):
        return self._communication.__exit__(
            exc_type,
            exc_value,
            traceback,
        )
