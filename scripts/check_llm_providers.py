import os

import requests
from dotenv import load_dotenv

load_dotenv()

PAYLOAD = {
    "messages": [
        {
            "role": "user",
            "content": 'Reply with a valid JSON object matching: {"status": "ok"}',
        }
    ],
    "response_format": {"type": "json_object"},
}


def check_provider(name: str, url: str, model: str, api_key: str, max_tokens: int) -> None:
    response = requests.post(
        url,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={**PAYLOAD, "model": model, "max_tokens": max_tokens},
        timeout=30,
    )
    response.raise_for_status()
    content = response.json()["choices"][0]["message"]["content"]
    print(f"{name}: {content}")


if __name__ == "__main__":
    check_provider(
        "Groq",
        "https://api.groq.com/openai/v1/chat/completions",
        "llama-3.3-70b-versatile",
        os.getenv("GROQ_API_KEY", ""),
        20,
    )
    check_provider(
        "Gemini",
        "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        "gemini-2.5-flash",
        os.getenv("GEMINI_API_KEY", ""),
        50,
    )
