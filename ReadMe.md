# Cloudflare Workers AI - Test
Testing Cloudflare Workers AI with data retrieval from a example module database
------------------------------

## Reference Documenation
- Docs: https://developers.cloudflare.com/workers-ai/
    - Models (with Function Calling): https://developers.cloudflare.com/workers-ai/models/?capabilities=Function+calling
    - Cloudflare Workers AI REST API Reference: https://developers.cloudflare.com/api/ai/methods/run-model/

---
## Setup

### 1. Download or clone this repository code and 'Open Folder' in VS Code

---
### 2. Create Virtual Environment

> `python -m venv .venv`

---
### 3. Activate Virtual Environment

> `./.venv/Scripts/activate`

---
### 4. Install required Python packages

> `pip install -r requirements.txt`

or

> `pip install requests`

> `pip install python-dotenv`

---
### 5. Create a Cloudflare account and Workers AI API Token
1. Register/log in at https://dash.cloudflare.com/sign-up
2. Select **'AI > Workers AI'** in the left-hand menu
3. Click the **'REST API'** button at the top right
4. Click to **'Create a Workers AI API Token'**
5. **Copy the API Token** along with the **Account ID**

---
### 6. Create new file `.env` with content as below (replacing values)

``` 
CLOUDFLARE_API_TOKEN=your_actual_token
CLOUDFLARE_ACCOUNT_ID=your_actual_account_id
```

---
### 7. Run and see console details/instructions... 

#### 7.1 Quick test of credentials (using llama)...

> `python test_cloudflare.py`

#### 7.2 Test Chatbot (computing tutor with Gemma 4)...

> `python test_ai.py`

#### 7.3 Test Function Calling for local data retrieval (with Gemma 4)...

> `python test_function_call.py`
---
## BONUS TASKS

### 8. Retrive Data from a SQLite Database

#### 8.1 Predefined Database Functions

Test Agent Calling for local data retrieval from SQLite Database (`/data/university.db`) using predifined functions (in `/data/db.py`, with Gemma 4)...

> `python test_db_function_call.py`

#### 8.2 Generative SQL

Test Agent Calling for local data retrieval from SQLite Database (`/data/university.db`) using generative SQL (automated genererated queries, with Gemma 4)...

> `python test_generative_sql_function_call.py`

--- 
### 9. Test the Agent in a Browser

#### 9.1 Install Flask

> `pip install flask`

#### 9.2 Launch User Interface and Test Agent Calling for local data retrieval 

This will retrieve data from SQLite Database (`/university-agent/data/university.db`) using either predefined functions in `/university-agent/data/db.py` or with generative SQL, depending on user selection.

Navigate to the agent directory
> `cd university-agent`

Launch agent UI
> `python app.py`

Open in browser at http://localhost:5000 and select between **Predefined Database Functions** and **Generative SQL**

---


## NOTES

Each user has '10,000' free 'Neurons' per day (which equate to compute). *"Neurons are our way of measuring AI outputs across different models *([See Below](#example-model-usage-costs))*, representing the GPU compute needed to perform your request."* (https://developers.cloudflare.com/workers-ai/platform/pricing/#what-are-neurons)

All limits reset daily at 00:00 UTC. If you exceed any one of the above limits, further operations will fail with an error.

[FYI] On 'Workers Paid' [upgraded package], you would be charged at $0.011 / 1,000 Neurons for any usage above the free allocation of 10,000 Neurons per day. Pricing/Neurons cost for models at https://developers.cloudflare.com/workers-ai/platform/pricing/#llm-model-pricing

### Function Calling example uses [Gemma 4](https://developers.cloudflare.com/workers-ai/models/gemma-4-26b-a4b-it/)

The model is not simply interchangeable and code changes would be necessary. Alternative models can be found at: https://developers.cloudflare.com/workers-ai/models/?capabilities=Function+calling (or log in and also fiter for *Cloudflare hosted models*). 

#### Example Model Usage Costs
Pricing/Neurons cost for models at https://developers.cloudflare.com/workers-ai/platform/pricing/#llm-model-pricing

> [@cf/google/gemma-4-26b-a4b-it](https://developers.cloudflare.com/workers-ai/models/gemma-4-26b-a4b-it/)
> - $0.10 per M input tokens
> - $0.30 per M output tokens
> - 9091 neurons per M input tokens
> - 27273 neurons per M output tokens

> [@cf/ibm-granite/granite-4.0-h-micro](https://developers.cloudflare.com/workers-ai/models/granite-4.0-h-micro/)
> - $0.017 per M input tokens
> - $0.112 per M output tokens
> - 1542 neurons per M input tokens
> - 10158 neurons per M output tokens

> [@cf/openai/gpt-oss-20b](https://developers.cloudflare.com/workers-ai/models/gpt-oss-20b/)
> - $0.20 per M input tokens
> - $0.30 per M output tokens
> - 18182 neurons per M input tokens
> - 27273 neurons per M output tokens

> [@cf/openai/gpt-oss-120b](https://developers.cloudflare.com/workers-ai/models/gpt-oss-120b/)
> - $0.35 per M input tokens
> - $0.75 per M output tokens
> - 31818 neurons per M input tokens
> - 68182 neurons per M output tokens