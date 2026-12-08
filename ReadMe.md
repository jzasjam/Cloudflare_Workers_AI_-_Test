

1. Create Virtual Environment

> `python -m venv .venv` or `py -m venv .venv`


2. Activate Virtual Environment

> `./.venv/Scripts/activate`


3. Install required Python packages

> `python -m pip install requests python-dotenv`


4. Create a Cloudflare account at https://dash.cloudflare.com/sign-up

5. Create new file `.env`

``` 
CLOUDFLARE_API_TOKEN=your_actual_token
CLOUDFLARE_ACCOUNT_ID=your_actual_account_id
```

6. Create new file `.gitignore`

```
# Python virtual environment
.venv/
venv/

# Environment variables and secrets
.env
.env.*

# Allow the example template
!.env.example

# Python generated files
__pycache__/
*.py[cod]

# SQLite databases
*.db
*.sqlite
*.sqlite3

# IDE files
.vscode/
```


7. Create `cloudflare_ai.py`

8. Create `test_ai.py`

9. Run `python test_ai.py`