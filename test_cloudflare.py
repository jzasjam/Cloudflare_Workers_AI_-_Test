
import os
import requests
from dotenv import load_dotenv

# Load credentials from .env
load_dotenv()

API_TOKEN = os.getenv("CLOUDFLARE_API_TOKEN")
ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID")

if not API_TOKEN or not ACCOUNT_ID:
    raise ValueError("Cloudflare credentials are missing")

# Select the AI model
model = "@cf/meta/llama-3.1-8b-instruct"

# Build the API URL
url = (
    f"https://api.cloudflare.com/client/v4/"
    f"accounts/{ACCOUNT_ID}/ai/run/{model}"
)

# Authentication headers
headers = {
    "Authorization": f"Bearer {API_TOKEN}",
    "Content-Type": "application/json"
}

# Our test prompt
data = {
    "prompt": "Explain what an AI agent is in three sentences."
}

print("Connecting to Cloudflare Workers AI...")

try:
    response = requests.post(
        url,
        headers=headers,
        json=data,
        timeout=90
    )

    response.raise_for_status()

    result = response.json()

    print("\nAI RESPONSE:")
    print("------------------------------")
    print(result["result"]["response"])
    print("------------------------------")

    print("\nSUCCESS: Cloudflare AI is working!")

except requests.exceptions.RequestException as error:
    print("\nAPI CONNECTION ERROR:")
    print(error)

except (KeyError, ValueError) as error:
    print("\nRESPONSE ERROR:")
    print(error)
