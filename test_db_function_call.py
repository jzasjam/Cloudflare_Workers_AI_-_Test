import os
import json
import requests
from dotenv import load_dotenv
from time import sleep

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


# ------------------------------------------------
# 1. OUR PYTHON FUNCTION (THE DB TOOL)
# ------------------------------------------------

from data.db import *


# ------------------------------------------------
# 2. DESCRIBE THE TOOLS TO GEMMA
# ------------------------------------------------
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_all_modules",
            "description": (
                "Retrieves all modules, including module code, name, assessment method, credits, assigned tutor and start date."
                "Return a list of all available university modules."
                "Each module is represented by its code."
                "Code can be used to look up module name, assessment, tutor, start date and credits."
                "If asked which modules a tutor teaches, don't stop at first name match, "
                "return all modules taught by that tutor or tutors with requested name."
                "eg: If asked which modules Jon teaches, return both COMP101 and COMP104."
                "eg: If asked how many differnt tutors exist, return the number of unique tutors in the module list."
            )
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_module_by_code",
            "description": (
                "Retrieves details for one module by its unique module code. "
                "Use this for questions asking about a module, including its name, "
                "assessment, tutor, start date, or credits. Do not use it to find "
                "which courses include the module."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "module_code": {
                        "type": "string",
                        "description": "The module code, e.g. COMP101"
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
                "Retrieves information about multiple modules using a list of module codes."
                "Look up information for multiple university modules."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "module_codes": {
                        "type": "array",
                        "items": {
                            "type": "string"
                        },
                        "description": (
                            "A list of module codes, e.g. ['COMP101', 'COMP102']"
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
                "Finds modules taught by a tutor. Supports partial matching against tutor names."
                "Find ALL module codes taught by tutors matching the supplied "
                "name or partial name. Always return every matching module. "
                "For example, Jon matches both Jon Zas-Jam and Jon French. "
                "Do not stop after finding the first matching tutor."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "tutor_name": {
                        "type": "string",
                        "description": (
                            "Find modules taught by a tutor using partial name matching. "
                            "Use this tool when asked which modules a tutor teaches, "
                            "how many tutors have a particular name, or how many modules "
                            "a tutor teaches. "
                            "For example, searching for Jon should find both Jon Zas-Jam "
                            "and Jon French."
                        )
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
                "Retrieves all courses, including course name and course leader."
                "Return a list of all available university courses."
                "Each course is represented by its name."
                "Name can be used to look up course leader and modules."
            )
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_courses_by_name",
            "description": (
                "Retrieves detailed information about one or more courses using their names."
                "Look up university course information, "
                "including each course name, course leader, and modules."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "course_names": {
                        "type": "array",
                        "items": {
                            "type": "string"
                        },
                        "description": "A list of course names, e.g. ['MSc Computing']"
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
                "Retrieves information about modules associated with courses."
                "Use this tool to find all modules associated with one or more courses "
                "for comparison and analysis."
                "Look up university course information, "
                "including its name, course leader, and modules."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "course_names": {
                        "type": "array",
                        "items": {
                            "type": "string"
                        },
                        "description": "A list of course names to retrieve modules for."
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
                "Finds the courses that include a specific module. "
                "Use this only when asked which course or courses include a module; "
                "it does not return the module's details."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "module_code": {
                        "type": "string",
                        "description": "The module code, e.g. COMP101"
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
                "Retrieves information about courses associated with a specific tutor."
                "Look up university tutor information, "
                "including their name and the courses they lead."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "tutor_name": {
                        "type": "string",
                        "description": (
                            "Find courses led by a tutor using partial name matching. "
                            "Use this tool when asked which courses a tutor leads, "
                            "how many tutors have a particular name, or how many courses "
                            "a tutor leads. "
                            "For example, searching for Jon should find both Jon Zas-Jam "
                            "and Jon French."
                        )
                    }
                },
                "required": ["tutor_name"]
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
        "max_completion_tokens": 400,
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
            "content": (
                "You are a helpful university computing assistant. "
                "Use get_module_by_code once for details about one module. "
                "For details about multiple modules, use get_modules_by_code once "
                "with all requested codes in module_codes. "
                "Use get_courses_by_module only when asked which courses include a module; "
                "it does not provide module details. "
                "When asked which modules a tutor teaches, use get_modules_by_tutor. "
                "When asked how many tutors match a name, use the tutor lookup "
                "and count the distinct matching tutors. "
                "Do not make repeated single-module calls when one call can answer "
                "the question. Do not invent module details."
            )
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
            print("[ FINAL ANSWER ]:")
            print("--------------------------------------------")
            print("\n > " + assistant_message.get("content", "")) 
            print("\n--------------------------------------------")
            break

        
        # ------------------------------------------------
        # 6. EXECUTE THE REQUESTED PYTHON FUNCTIONS
        # ------------------------------------------------

        # Save assistant message before tool responses
        messages.append(assistant_message)

        # Execute requested functions
        for tool_call in tool_calls:
            function_name = tool_call["function"]["name"]
            arguments = json.loads(tool_call["function"]["arguments"])

            print("\nGemma requested a function call:")
            print(" - Function:", function_name)
            print("   - Arguments:", json.dumps(arguments))

            if function_name == "jzasjam":
                result = jzasjam()

            elif function_name == "get_all_modules":
                result = get_all_modules()

            elif function_name == "get_modules_by_tutor":
                result = get_modules_by_tutor(arguments["tutor_name"])

            elif function_name == "get_module_by_code":
                result = get_module_by_code(arguments["module_code"])

            elif function_name == "get_modules_by_code":
                result = get_modules_by_code(arguments["module_codes"])

            elif function_name == "get_all_courses":
                result = get_all_courses()

            elif function_name == "get_courses_by_name":
                result = get_courses_by_name(arguments["course_names"])

            elif function_name == "get_modules_by_course":
                result = get_modules_by_course(arguments["course_names"])

            elif function_name == "get_courses_by_module":
                result = get_courses_by_module(arguments["module_code"])

            elif function_name == "get_courses_by_tutor":
                result = get_courses_by_tutor(arguments["tutor_name"])

            else:
                raise ValueError(
                    f"Unknown function requested: {function_name}"
                )

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call["id"],
                "content": json.dumps(result),
            })

    else:
        print("Gemma did not finish within ten requests.")

    sleep(5)  # Optional: Add a short delay before the next request
