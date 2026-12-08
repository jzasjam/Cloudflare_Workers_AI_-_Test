

## 1. Create Virtual Environment

> `python -m venv .venv`


## 2. Activate Virtual Environment

> `./.venv/Scripts/activate`


## 3. Install required Python packages

> `pip install -r requirements.txt`

or

> `pip install requests`

> `pip install python-dotenv`


## 4. Create a Cloudflare account and Workers AI API Token
1. Register/log in at https://dash.cloudflare.com/sign-up
2. Select **'AI > Workers AI'** in the left-hand menu
3. Click the **'REST API'** button at the top right
4. Click to **'Create a Workers AI API Token'**
5. **Copy the API Token** along with the **Account ID**

## 5. Create new file `.env` with content as below (replacing values)

``` 
CLOUDFLARE_API_TOKEN=your_actual_token
CLOUDFLARE_ACCOUNT_ID=your_actual_account_id
```

## 6. Run and see console details/instructions... 

> Quick test of crentials...
>
> `python test_cloudflare.py`

> Chatbot (computing tutor)...
>
> `python test_ai.py`

> Function Calling...
>
> `python test_function_call.py`

