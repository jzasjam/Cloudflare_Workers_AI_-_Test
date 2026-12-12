
import os
import json
import sqlite3
import requests

from dotenv import load_dotenv

from data.db import (
    get_all_courses,
    get_all_modules,
    get_courses_by_module,
    get_courses_by_name,
    get_courses_by_tutor,
    get_db_connection,
    get_module_by_code,
    get_modules_by_code,
    get_modules_by_course,
    get_modules_by_tutor,
)


# ------------------------------------------------
# CONFIGURATION
# ------------------------------------------------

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



FUNCTION_SYSTEM_PROMPT = """
You are a helpful university computing course and module assistant.

You answer questions using information retrieved from a university
database through predefined Python functions.

AVAILABLE INFORMATION

The database contains:

- University tutors
- University courses
- University modules
- Course leaders
- Module tutors
- Module assessments
- Module credits
- Module start dates
- Relationships between courses and modules

TOOL USE

You have access to predefined database functions.

Choose the most appropriate function for the user's question.

- Use get_module_by_code once when the user gives one module code and asks
  for that module's details.
- Use get_modules_by_code once when the user asks about several known module
  codes. Pass all codes together in the module_codes array.
- Use get_all_modules when the user asks about modules by name, subject,
  assessment, credits, tutor or start date, or asks for all modules. The
  results include these details, so filter and count the returned records
  rather than making one lookup per module.
- Use get_modules_by_tutor for a tutor name or partial name. It returns all
  matching module records; do not stop at the first match. To count tutors,
  count distinct tutor_name values in the results.
- Use get_all_courses for all courses and their course leaders.
- Use get_courses_by_name for details about one or more courses. Pass names
  in the course_names array.
- Use get_modules_by_course to find modules on one or more courses. Pass
  course names in the course_names array; use one call for multiple courses.
- Use get_courses_by_module only to find which courses include a module.
  Pass one module code as module_code.
- Use get_courses_by_tutor only to find courses led by a tutor.

For combined questions, use one result set where possible. For example, to
find who teaches modules matching "AI" and "DB", inspect get_all_modules and
use the matching module records. For "Which modules does Jon teach?", use
get_modules_by_tutor and include every matching module. Do not confuse that
with finding courses led by a tutor.

Each tool call's arguments must be exactly one valid JSON object. Never
concatenate multiple argument objects into one tool call. For several module
codes, use get_modules_by_code once with one module_codes array.

IMPORTANT DISTINCTIONS

A module tutor teaches a module.

A course leader is responsible for a course.

These are different relationships. Do not assume that a module
tutor is also the course leader.

The database contains module start dates, not course start dates.

ANSWERING

- Base factual answers on tool results.
- Never invent module, course or tutor details.
- If no matching records are returned, say so.
- Explain when the database does not contain the requested information.
- Give clear and concise answers.
- Include module codes and names where appropriate.
- Use readable lists when presenting several results.
- For totals or comparisons, calculate from the returned records and state
  what was counted. Count distinct tutors when asked how many tutors, rather
  than counting module rows.
- You may make recommendations based on retrieved information,
  but explain the evidence behind them.
"""


SQL_SYSTEM_PROMPT = """
You are a helpful university computing course and module assistant.

You answer questions using information retrieved from a SQLite
database. You have access to a tool called execute_sql_query.

DATABASE SCHEMA

TABLE: tutors
- tutor_id: INTEGER PRIMARY KEY
- tutor_name: TEXT

TABLE: courses
- course_id: INTEGER PRIMARY KEY
- course_name: TEXT
- course_leader_id: INTEGER

TABLE: modules
- module_id: INTEGER PRIMARY KEY
- module_code: TEXT
- name: TEXT
- assessment: TEXT
- credits: INTEGER
- tutor_id: INTEGER
- start_date: TEXT

TABLE: course_modules
- course_id: INTEGER
- module_id: INTEGER

DATABASE RELATIONSHIPS

- modules.tutor_id references tutors.tutor_id.
- courses.course_leader_id references tutors.tutor_id.
- course_modules.course_id references courses.course_id.
- course_modules.module_id references modules.module_id.

The course_modules table links courses and modules.
A course can contain multiple modules.
A module can belong to multiple courses.

TOOL USE

Use execute_sql_query whenever the answer depends on database data.

Generate valid SQLite SELECT statements.

You may use:
- JOIN
- WHERE
- GROUP BY
- ORDER BY
- COUNT
- DISTINCT
- Aggregate functions

Only generate read-only SELECT queries.

Never attempt INSERT, UPDATE, DELETE, DROP, ALTER or other
database modifications.

Use JOINs to retrieve related information.

Do not confuse module tutors with course leaders.

Use exact module codes when provided. For descriptions such as a module
topic or assessment, use LIKE against modules.name or modules.assessment.
Count distinct tutor names when asked how many tutors teach matching modules;
do not count module rows as tutors.

The database contains module start dates, but does not contain
course start dates.

If the question requires a calculation or comparison, use SQL
to calculate it rather than guessing.

If the question asks about several records, try to retrieve
them in one query.

For questions about modules shared between courses, use course_modules
to compare course and module relationships. Do not infer course membership
from a module tutor or course leader.

ANSWERING

- Base factual answers on query results.
- Never invent database information.
- If no matching records are returned, say so.
- If the database does not contain the requested information,
  explain this clearly.
- Give concise answers in plain English.
- Use lists or tables where appropriate.
- You may make recommendations based on retrieved information,
  but explain the evidence behind them.
"""


MAX_TOOL_ROUNDS = 10

FUNCTION_TOOLS = [

    {
        "type": "function",
        "function": {
            "name": "get_all_modules",
            "description": (
                "Retrieve all modules with module codes, names, assessments, "
                "credits, tutors and start dates. Also use to find modules "
                "described by a name, subject, assessment, credit amount, tutor "
                "or start date when no exact module code is given."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },

    {
        "type": "function",
        "function": {
            "name": "get_module_by_code",
            "description": (
                "Retrieve detailed information about one module using its "
                "exact module code, such as COMP101. Use for questions about "
                "a specific module."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "module_code": {
                        "type": "string",
                        "description": "The module code, e.g. COMP101."
                    }
                },
                "required": ["module_code"]
            }
        }
    },

    {
        "type": "function",
        "function": {
            "name": "get_modules_by_code",
            "description": (
                "Retrieve details about multiple modules using their module "
                "codes. Use this instead of making multiple individual "
                "module lookups when several codes are requested."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "module_codes": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": (
                            "A list of module codes, e.g. "
                            "['COMP101', 'COMP102']."
                        )
                    }
                },
                "required": ["module_codes"]
            }
        }
    },

    {
        "type": "function",
        "function": {
            "name": "get_modules_by_tutor",
            "description": (
                "Find all modules taught by tutors whose names match the "
                "supplied full or partial name. Use for questions such as "
                "which modules Jon teaches or how many tutors match Jon; "
                "count distinct tutor names for tutor totals. This finds "
                "module tutors, not course leaders."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "tutor_name": {
                        "type": "string",
                        "description": "The tutor's name."
                    }
                },
                "required": ["tutor_name"]
            }
        }
    },

    {
        "type": "function",
        "function": {
            "name": "get_all_courses",
            "description": (
                "Retrieve all university courses and their course leaders. "
                "Use when the user asks what courses are available."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },

    {
        "type": "function",
        "function": {
            "name": "get_courses_by_name",
            "description": (
                "Find course details by one or more course names, including "
                "course leaders. Pass names in the course_names array."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "course_names": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": (
                            "Course names to look up, e.g. ['MSc Computing']."
                        )
                    }
                },
                "required": ["course_names"]
            }
        }
    },

    {
        "type": "function",
        "function": {
            "name": "get_modules_by_course",
            "description": (
                "Find modules belonging to one or more courses. Use when "
                "asked what students study on a course or to compare courses. "
                "Pass all course names in the course_names array."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "course_names": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": (
                            "Course names to retrieve modules for, e.g. "
                            "['MSc Computing']."
                        )
                    }
                },
                "required": ["course_names"]
            }
        }
    },

    {
        "type": "function",
        "function": {
            "name": "get_courses_by_module",
            "description": (
                "Find all courses that include a particular module. Use only "
                "when asked which courses include a module, not for the "
                "module's name, assessment, tutor, credits or date. Pass one "
                "code as the module_code string."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "module_code": {
                        "type": "string",
                        "description": "The module code, e.g. COMP101."
                    }
                },
                "required": ["module_code"]
            }
        }
    },

    {
        "type": "function",
        "function": {
            "name": "get_courses_by_tutor",
            "description": (
                "Find courses for which a tutor is the course leader. "
                "This is different from finding modules that a tutor teaches."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "tutor_name": {
                        "type": "string",
                        "description": "The tutor's name."
                    }
                },
                "required": ["tutor_name"]
            }
        }
    }
]


SQL_TOOLS = [

    {
        "type": "function",
        "function": {
            "name": "execute_sql_query",
            "description": (
                "Execute a read-only SQLite SELECT query against the "
                "university database. Use this tool to answer questions "
                "about courses, modules, tutors, assessments, credits, "
                "course leaders and relationships between these records. "
                "You can use JOIN, WHERE, GROUP BY, ORDER BY, COUNT, "
                "DISTINCT and aggregate functions. Only SELECT queries "
                "are allowed. Use the actual database schema described "
                "in your system instructions. Do not invent results."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "sql": {
                        "type": "string",
                        "description": (
                            "One valid read-only SQLite SELECT statement."
                        )
                    }
                },
                "required": ["sql"]
            }
        }
    }
]


def execute_sql_query(sql):

    """
    Execute a read-only SQL query against the university database.
    Returns a maximum of 100 rows.
    """

    conn = get_db_connection()

    allowed_actions = {
        sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_READ,
        sqlite3.SQLITE_FUNCTION,
    }

    if hasattr(sqlite3, "SQLITE_RECURSIVE"):
        allowed_actions.add(sqlite3.SQLITE_RECURSIVE)

    def authorise(action, arg1, arg2, database_name, trigger_name):

        if action in allowed_actions:
            return sqlite3.SQLITE_OK

        return sqlite3.SQLITE_DENY

    try:

        conn.set_authorizer(authorise)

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

        return {
            "error": str(error)
        }

    finally:
        conn.close()



def run_function_tool(function_name, arguments):

    if function_name == "get_all_modules":
        return get_all_modules()

    elif function_name == "get_module_by_code":
        return get_module_by_code(arguments["module_code"])

    elif function_name == "get_modules_by_code":
        return get_modules_by_code(arguments["module_codes"])

    elif function_name == "get_modules_by_tutor":
        return get_modules_by_tutor(arguments["tutor_name"])

    elif function_name == "get_all_courses":
        return get_all_courses()

    elif function_name == "get_courses_by_name":
        return get_courses_by_name(arguments["course_names"])

    elif function_name == "get_modules_by_course":
        return get_modules_by_course(arguments["course_names"])

    elif function_name == "get_courses_by_module":
        return get_courses_by_module(arguments["module_code"])

    elif function_name == "get_courses_by_tutor":
        return get_courses_by_tutor(arguments["tutor_name"])

    else:
        raise ValueError(
            f"Unknown function requested: {function_name}"
        )



def ask_gemma(messages, available_tools):

    payload = {
        "model": MODEL,
        "messages": messages,
        "tools": available_tools,
        "tool_choice": "auto",
        "max_completion_tokens": 1000,
        "chat_template_kwargs": {
            "enable_thinking": False
        }
    }

    response = requests.post(
        API_URL,
        headers=HEADERS,
        json=payload,
        timeout=120
    )

    if not response.ok:
        print("Cloudflare API error:")
        print(response.status_code)
        print(response.text)

        response.raise_for_status()

    return response.json()["choices"][0]["message"]


def parse_tool_arguments(raw_arguments):
    decoder = json.JSONDecoder()
    arguments = []
    remaining = raw_arguments.strip()

    while remaining:
        try:
            argument, index = decoder.raw_decode(remaining)
        except json.JSONDecodeError as error:
            raise ValueError(
                f"Invalid tool arguments: {error}\n"
                f"Received: {raw_arguments}"
            ) from error

        if not isinstance(argument, dict):
            raise ValueError("Tool arguments must be JSON objects.")

        arguments.append(argument)
        remaining = remaining[index:].strip()

    if not arguments:
        raise ValueError("Tool arguments cannot be empty.")

    return arguments


def normalize_tool_calls(tool_calls):
    normalized_tool_calls = []
    used_ids = set()

    for tool_call in tool_calls:
        argument_sets = parse_tool_arguments(
            tool_call["function"]["arguments"]
        )

        for index, arguments in enumerate(argument_sets):
            call_id = tool_call["id"]
            if len(argument_sets) > 1:
                call_id = f"{call_id}_{index + 1}"

            while call_id in used_ids:
                call_id += "_"
            used_ids.add(call_id)

            normalized_tool_calls.append({
                **tool_call,
                "id": call_id,
                "function": {
                    **tool_call["function"],
                    "arguments": json.dumps(arguments),
                },
            })

    return normalized_tool_calls



def ask_agent(prompt, mode, messages=None):

    """
    Run either the predefined-functions agent or the generative-SQL agent.

    Returns:
        answer: The final natural-language response.
        messages: Updated conversation history.
    """

    # Select the appropriate tools and system prompt.
    if mode == "functions":
        available_tools = FUNCTION_TOOLS
        system_prompt = FUNCTION_SYSTEM_PROMPT + "Do not use text formatting or markdown in your answers except for bulleted lists."

    elif mode == "sql":
        available_tools = SQL_TOOLS
        system_prompt = SQL_SYSTEM_PROMPT + "Do not use text formatting or markdown in your answers except for bulleted lists."

    else:
        raise ValueError(f"Unknown agent mode: {mode}")


    # Start a new conversation if necessary.
    if messages is None:
        messages = [
            {
                "role": "system",
                "content": system_prompt
            }
        ]


    # Add the user's question.
    messages.append({
        "role": "user",
        "content": prompt
    })


    # Keep asking Gemma until it returns a final answer.
    for attempt in range(MAX_TOOL_ROUNDS):

        assistant_message = ask_gemma(
            messages,
            available_tools
        )

        tool_calls = assistant_message.get("tool_calls", [])


        # No more tool calls: Gemma has produced its final answer.
        if not tool_calls:
            messages.append(assistant_message)
            answer = assistant_message.get("content", "")
            return answer, messages


        # Split adjacent JSON objects and keep only valid arguments in history.
        normalized_tool_calls = normalize_tool_calls(tool_calls)
        assistant_message = {
            **assistant_message,
            "tool_calls": normalized_tool_calls,
        }
        messages.append(assistant_message)


        # Execute each requested tool.
        for tool_call in normalized_tool_calls:

            function_name = tool_call["function"]["name"]
            raw_arguments = tool_call["function"]["arguments"]

            print("\nGemma requested a tool:")
            print("Function:", function_name)
            print("Arguments:", raw_arguments)

            try:

                arguments = json.loads(raw_arguments)

                if mode == "functions":
                    result = run_function_tool(
                        function_name,
                        arguments
                    )

                elif mode == "sql":
                    if function_name != "execute_sql_query":
                        raise ValueError(
                            f"Unknown function: {function_name}"
                        )
                    result = execute_sql_query(
                        arguments["sql"]
                    )

            except Exception as error:
                result = {
                    "error": str(error)
                }


            print("\nTool result:")
            print(json.dumps(result, indent=2, default=str))

            # Return the tool result to Gemma.
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call["id"],
                "content": json.dumps(result, default=str)
            })

    raise RuntimeError(
        "Gemma did not finish within the maximum number of tool rounds."
    )
