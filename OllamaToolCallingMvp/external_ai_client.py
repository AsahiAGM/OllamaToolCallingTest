from pathlib import Path

from oca_external_communication import ExternalAICommunication


class ExternalAIClient:
    """OCAから外部AI通信MVPを利用するための接続クライアント。"""

    def __init__(self):
        self._communication = ExternalAICommunication()

    def start(self):
        """ブラウザーセッションを開始する。"""
        self._communication.start()
        return self

    def send_prompt(self, prompt: str) -> bool:
        """外部AIへプロンプトを送信する。"""
        return self._communication.send_prompt(prompt)

    def read_response(self, response_file_path: str | Path) -> str:
        """手動保存された外部AIの回答ファイルを読み込む。"""
        return self._communication.read_response(response_file_path)

    def close(self) -> None:
        """ブラウザーセッションを終了する。"""
        self._communication.close()

    def __enter__(self):
        return self.start()

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
