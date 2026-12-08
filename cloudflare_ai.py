
import os
from urllib import response
import requests
from dotenv import load_dotenv

# Load credentials from .env
load_dotenv()

API_TOKEN = os.getenv("CLOUDFLARE_API_TOKEN")
ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID")

# MODEL = "@cf/meta/llama-3.1-8b-instruct"
MODEL = "@cf/google/gemma-4-26b-a4b-it"

def ask_ai(prompt):

    if not API_TOKEN or not ACCOUNT_ID:
        raise ValueError(
            "Cloudflare credentials missing. "
            "Check your .env file."
        )

    url = (
        f"https://api.cloudflare.com/client/v4/"
        f"accounts/{ACCOUNT_ID}/ai/run/{MODEL}"
    )

    headers = {
        "Authorization": f"Bearer {API_TOKEN}",
        "Content-Type": "application/json"
    }

    system_prompt = (
        "You are a helpful computing tutor. "
        "Answer clearly and concisely. "
        "Use plain text only. "
        "Do not include image links, HTML or Markdown images. "
        "Keep answers to approximately 100 words."
    )

    # Gemma uses messages; Llama example uses prompt
    if "gemma" in MODEL.lower():
        data = {
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 1024,
            "chat_template_kwargs": {
                "enable_thinking": False
            }
        }
    else:
        data = {
            "prompt": (
                system_prompt + "\n\n"
                f"Question: {prompt}"
            ),
            "max_tokens": 400
        }
    
    response = requests.post(
        url,
        headers=headers,
        json=data,
        timeout=90
    )

    response.raise_for_status()

    result = response.json()

    # Handle different model response formats
    output = result.get("result", {})

    if "response" in output:
        return output["response"]

    if "choices" in output:
        return output["choices"][0]["message"]["content"]

    raise ValueError(
        f"Unexpected model response: {result}"
    )