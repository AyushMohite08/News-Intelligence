import os
import requests
from dotenv import load_dotenv

load_dotenv()

resp = requests.post(
    'https://api.groq.com/openai/v1/chat/completions',
    headers={
        'Authorization': f'Bearer {os.getenv("GROQ_API_KEY")}', 
        'Content-Type': 'application/json'
    },
    json={
        "model": "llama-3.3-70b-versatile",
        "messages": [
            {
                "role": "user",
                "content": "Reply with a valid JSON object matching: {\"status\": \"ok\"}"
            }
        ],
        "response_format": {
            "type": "json_object"
        },
        "max_tokens": 20
    }
)

print('Groq:', resp.status_code, resp.json()['choices'][0]['message']['content'])

resp = requests.post(
    'https://generativelanguage.googleapis.com/v1beta/openai/chat/completions',
    headers={
        'Authorization': f'Bearer {os.getenv("GEMINI_API_KEY")}', 
        'Content-Type': 'application/json'
    },
    json={
        "model": "gemini-2.5-flash",
        "messages": [
            {
                "role": "user",
                "content": "Reply with a valid JSON object matching: {\"status\": \"ok\"}"
            }
        ],
        "response_format": {
            "type": "json_object"
        },
        "max_tokens": 50
    }
)

print('Gemini:', resp.status_code, resp.json()['choices'][0]['message']['content'])