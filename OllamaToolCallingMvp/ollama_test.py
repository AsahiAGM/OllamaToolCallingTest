
import json
from urllib.request import Request, urlopen


url = "http://localhost:11434/api/chat"

payload = {
    "model": "qwen3.5:9b",
    "messages": [
        {
            "role": "user",
            "content": "日本語で「接続成功」とだけ答えてください。"
        }
    ],
    "stream": False
}

request = Request(
    url,
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST"
)

with urlopen(request, timeout=300) as response:
    response_data = json.loads(
        response.read().decode("utf-8")
    )

print(response_data["message"]["content"])
