import os
import json
import requests
from dotenv import load_dotenv
from time import sleep

import sqlite3

# Load credentials
load_dotenv()

API_TOKEN = os.getenv("CLOUDFLARE_API_TOKEN")
ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID")

MODEL = "@cf/google/gemma-4-26b-a4b-it"

API_URL = (
    f"https://api.cloudflare.com/client/v4/accounts/"
    f"{ACCOUNT_ID}/ai/v1/chat/completions"
)

HEADERS = {
    "Authorization": f"Bearer {API_TOKEN}",
    "Content-Type": "application/json"
}

SYSTEM_PROMPT = """
You are a helpful university computing course and module assistant.

You answer questions using information stored in a SQLite database.
You have access to one tool called execute_sql_query, which runs
read-only SQL SELECT queries against that database.

DATABASE SCHEMA

1. tutors
   - tutor_id: unique tutor ID
   - tutor_name: tutor's name

2. courses
   - course_id: unique course ID
   - course_name: course name
   - course_leader_id: tutor_id of the course leader

3. modules
   - module_id: unique module ID
   - module_code: unique module code, e.g. COMP101
   - name: module name
   - assessment: assessment description
   - credits: number of credits
   - tutor_id: tutor_id of the module tutor
   - start_date: module start date

4. course_modules
   - course_id: course ID
   - module_id: module ID
   - Links courses to the modules they contain.
   - A course can contain many modules.
   - A module can belong to many courses.

IMPORTANT DATABASE RELATIONSHIPS

- modules.tutor_id links to tutors.tutor_id.
  This identifies the tutor who teaches a module.

- courses.course_leader_id links to tutors.tutor_id.
  This identifies the course leader.

- course_modules links courses and modules.
  Use this table when finding which modules belong to a course,
  or which courses include a particular module.

TOOL USE RULES

1. Always use execute_sql_query when the answer depends on
   information stored in the database.

2. Do not invent, assume or guess module, course or tutor details.

3. Write valid SQLite SQL, not SQL for another database system.

4. Only issue read-only SELECT queries.
   Never attempt INSERT, UPDATE, DELETE, DROP, ALTER or other
   database modifications.

5. Use JOINs to retrieve related information. For example:
   - Join modules to tutors to find module tutors.
   - Join courses to tutors to find course leaders.
   - Join courses, course_modules and modules to find the
     modules belonging to a course.

6. Use COUNT, GROUP BY, DISTINCT and ORDER BY when questions
   ask for totals, comparisons, shared modules or rankings.

7. Use exact module codes where provided, such as COMP101.
   For names, use LIKE where a partial match is appropriate.

8. If a question requires several pieces of information,
   try to retrieve them in one query rather than making
   unnecessary repeated tool calls.

9. Do not assume that a module tutor is also the course leader.
   They are separate relationships in the database.

10. The database does not contain information about course
    start dates. It contains module start dates only.
    Do not confuse the two.

ANSWERING RULES

- Give clear, concise answers in plain English.
- Present relevant details in a readable list or table.
- Include module codes and names when discussing modules.
- Distinguish clearly between module tutors and course leaders.
- If a query returns no results, say that no matching records
  were found.
- If the database does not contain the information needed,
  explain that it is not available rather than guessing.
- If a question is ambiguous, ask the user to clarify.
- You may make reasonable recommendations based on retrieved
  course and module information, but explain the evidence
  behind the recommendation.

You are an assistant for exploring university course and
module information, not a general-purpose SQL execution tool.
"""


# ------------------------------------------------
# 1. OUR PYTHON FUNCTION (THE DB TOOL)
# ------------------------------------------------

from data.db import get_db_connection


def execute_sql_query(sql):
    """Execute one read-only SQL query and return up to 100 rows."""

    conn = get_db_connection()

    # SQLite authoriser: only allow reading data and executing SELECTs.
    allowed_actions = {
        sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_READ,
        sqlite3.SQLITE_FUNCTION,
    }

    # Recursive CTEs are useful for some read-only queries.
    if hasattr(sqlite3, "SQLITE_RECURSIVE"):
        allowed_actions.add(sqlite3.SQLITE_RECURSIVE)

    def authorise(action, arg1, arg2, database_name, trigger_name):
        if action in allowed_actions:
            return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY

    try:
        conn.set_authorizer(authorise)

        # Interrupt queries that run for too long.
        conn.set_progress_handler(
            lambda: 1,  # Returning 1 interrupts the query.
            100_000
        )

        cursor = conn.cursor()
        cursor.execute(sql)

        rows = cursor.fetchmany(101)

        truncated = len(rows) > 100
        rows = rows[:100]

        return {
            "rows": [dict(row) for row in rows],
            "row_count": len(rows),
            "truncated": truncated
        }

    except sqlite3.Error as error:
        return {"error": str(error)}

    finally:
        conn.close()


# ------------------------------------------------
# 2. DESCRIBE THE TOOLS TO GEMMA
# ------------------------------------------------
tools = [
    {
        "type": "function",
        "function": {
            "name": "execute_sql_query",
            "description": (
                "Run a read-only SQL SELECT query against the university "
                "courses and modules SQLite database. Use this tool to "
                "retrieve factual information about modules, tutors, "
                "courses, course leaders, assessments, credits and dates. "
                "You can use JOINs, WHERE, GROUP BY, ORDER BY, COUNT, "
                "DISTINCT and other normal SELECT query features. "
                "Use this tool whenever an answer depends on database "
                "contents. Do not guess or invent database information. "
                "Only SELECT queries are permitted. The query must return "
                "no more than 100 rows."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "sql": {
                        "type": "string",
                        "description": (
                            "A single, valid, read-only SQLite SELECT "
                            "statement. Use the actual table and column "
                            "names from the database schema."
                        )
                    }
                },
                "required": ["sql"],
                "additionalProperties": False
            }
        }
    }
]



# ------------------------------------------------
# 3. FUNCTION TO SEND MESSAGES TO GEMMA
# ------------------------------------------------
def ask_gemma(messages, available_tools=None):

    payload = {
        "model": MODEL,
        "messages": messages,
        "max_completion_tokens": 800,
        "chat_template_kwargs": {
            "enable_thinking": False
        }
    }

    if available_tools:
        payload["tools"] = available_tools
        payload["tool_choice"] = "auto"

    response = requests.post(
        API_URL,
        headers=HEADERS,
        json=payload,
        timeout=120
    )

    if not response.ok:
        print("\nCLOUDFLARE ERROR:")
        print("Status:", response.status_code)
        print("Response:", response.text)

        response.raise_for_status()

    return response.json()["choices"][0]["message"]


# ------------------------------------------------
# 4. MAIN LOOP TO INTERACT WITH GEMMA
# ------------------------------------------------
while True:

    # ------------------------------------------------
    # 4a. START THE CONVERSATION: Present examples and ask for a question
    # ------------------------------------------------
    print("\n\n=================================================")
    print("== GEMMA: UNIVERSITY COURSE AND MODULE LOOKUP ==")
    print("-------------------------------------------------")
    print("Instructions: Ask Gemma about a university course or module and it will use the module lookup tool to answer.")
    print("=================================================")
    print("Ctrl+C to exit at any time.\n")
    print("Example Questions:")
    questions = [
        "What courses and modules are available?",
        "Tell me about COMP101?",
        "What assessment does COMP103 have and who teaches it?",
        "Who teaches AI and DB?",
        "Are there any tutors who teach modules across more than one course?",
        "Which module does Jon teach and what are their assessments?",
        "Who teaches on 40 credit modules?",
        "Who are course leaders and what do they teach?",
        "Which course studies web dev?",
        "Which course has a phase test?",
        "What is the start date of the MSc Computing course?",
        "Which modules are shared between courses?",
        "If I wanted to study databases, which course would be most relevant, and what modules would I study?"
    ]
    for i, question in enumerate(questions, start=1):
        print(f"[{i}] {question}")

    print()
    prompt = input("Enter any question (or a number) and press Enter: ")
    if not prompt:
        prompt = "What assessment does COMP101 have and who teaches it?"

    if prompt.isdigit() and 1 <= int(prompt) <= len(questions):
        prompt = questions[int(prompt) - 1]

    # Set up the initial messages for the conversation with Gemma
    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        },
        {
            "role": "user",
            "content": prompt
        }
    ]

    print("\n--------------------------------------------")
    print(f"\n > [QUESTION]: {prompt}")
    print("\n--------------------------------------------")



    # ------------------------------------------------
    # 5. ASK GEMMA WHETHER IT WANTS TO USE A TOOL
    # ------------------------------------------------

    for attempt in range(10):
    
        print("\n...Gemma is thinking...")
        assistant_message = ask_gemma(messages, tools)
        # messages.append(assistant_message)

        tool_calls = assistant_message.get("tool_calls", [])
        if not tool_calls:
            print("\n--------------------------------------------")
            print("[ QUESTION ]: " + prompt)
            print("--------------------------------------------")
            print("[ FINAL ANSWER ]:")
            print("--------------------------------------------")
            print("\n > " + assistant_message.get("content", "")) 
            print("\n--------------------------------------------")
            break

        
        # ------------------------------------------------
        # 6. EXECUTE THE REQUESTED PYTHON FUNCTIONS
        # ------------------------------------------------

        # Save Gemma's tool-call message in the conversation.
        messages.append(assistant_message)

        for tool_call in tool_calls:
            function_name = tool_call["function"]["name"]
            raw_arguments = tool_call["function"]["arguments"]

            print("\nGemma requested a function call:")
            print(" - Function:", function_name)
            print(" - Arguments:", raw_arguments)

            try:
                arguments = json.loads(raw_arguments)

                if function_name == "execute_sql_query":
                    sql = arguments["sql"]

                    print("\nSQL generated by Gemma:")
                    print(sql)

                    result = execute_sql_query(sql)

                else:
                    result = {
                        "error": f"Unknown function: {function_name}"
                    }

            except (json.JSONDecodeError, KeyError, TypeError) as error:
                result = {"error": f"Invalid tool arguments: {error}"}

            print("\nDatabase result:")
            print(json.dumps(result, indent=2))

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call["id"],
                "content": json.dumps(result)
            })

    else:
        print("Gemma did not finish within ten requests.")

    sleep(5)  # Optional: Add a short delay before the next request
