# Cloudflare Workers AI - Test
Testing Cloudflare Workers AI with data retrieval from a example module database
------------------------------
Cloudflare Workers AI REST API Reference: https://developers.cloudflare.com/api/ai/methods/run-model/

### 1. Download or clone this repository code and 'Open Folder' in VS Code


### 2. Create Virtual Environment

> `python -m venv .venv`


### 3. Activate Virtual Environment

> `./.venv/Scripts/activate`


### 4. Install required Python packages

> `pip install -r requirements.txt`

or

> `pip install requests`

> `pip install python-dotenv`


### 5. Create a Cloudflare account and Workers AI API Token
1. Register/log in at https://dash.cloudflare.com/sign-up
2. Select **'AI > Workers AI'** in the left-hand menu
3. Click the **'REST API'** button at the top right
4. Click to **'Create a Workers AI API Token'**
5. **Copy the API Token** along with the **Account ID**

### 6. Create new file `.env` with content as below (replacing values)

``` 
CLOUDFLARE_API_TOKEN=your_actual_token
CLOUDFLARE_ACCOUNT_ID=your_actual_account_id
```

### 7. Run and see console details/instructions... 

> Quick test of credentials (using llama)...
>
> `python test_cloudflare.py`

> Chatbot (computing tutor with Gemma 4)...
>
> `python test_ai.py`

> Function Calling for local data retrieval (with Gemma 4)...
>
> `python test_function_call.py`


---


## NOTES

### Function Calling example uses [Gemma 4](https://developers.cloudflare.com/workers-ai/models/gemma-4-26b-a4b-it/)

Alternative models can be found at: https://developers.cloudflare.com/workers-ai/models/?capabilities=Function+calling (or log in and also fiter for *Cloudflare hosted models*)

> [@cf/google/gemma-4-26b-a4b-it](https://developers.cloudflare.com/workers-ai/models/gemma-4-26b-a4b-it/) = $0.10 per M input tokens, $0.30 per M output tokens

> [@cf/ibm-granite/granite-4.0-h-micro](https://developers.cloudflare.com/workers-ai/models/granite-4.0-h-micro/) = $0.017 per M input tokens, $0.112 per M output tokens

> [@cf/openai/gpt-oss-20b](https://developers.cloudflare.com/workers-ai/models/gpt-oss-20b/) = $0.20 per M input tokens, $0.30 per M output tokens

> [@cf/openai/gpt-oss-120b](https://developers.cloudflare.com/workers-ai/models/gpt-oss-120b/) = $0.35 per M input tokens, $0.75 per M output tokens