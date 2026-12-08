import os
import json
import requests
from dotenv import load_dotenv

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
# 1. OUR PYTHON FUNCTION (THE TOOL)
# ------------------------------------------------

# Fictional university module database
modules = {
    "COMP101": {
        "name": "Introduction to Programming",
        "assessment": "100% coursework",
        "credits": 20,
        "Tutor": "Jon Zas-Jam"
    },
    "COMP102": {
        "name": "Database Systems",
        "assessment": "60% coursework, 40% examination",
        "credits": 20,
        "Tutor": "Dr Naj Ul"
    },
    "COMP103": {
        "name": "Artificial Intelligence",
        "assessment": "50% project, 50% examination",
        "credits": 20,
        "Tutor": "Dr A. I. Bot"
    }
}

# Return a list of all available university modules
def module_list():
    return list(modules.keys())

# Return information about a specific module using its module code
def get_module_information(module_code):

    module_code = module_code.upper()

    if module_code in modules:
        return modules[module_code]

    return {
        "error": f"Module {module_code} was not found."
    }

# Return a list of module codes taught by a specific tutor
def get_module_by_tutor(tutor_name):
    # Fuzzy name matching for tutor names
    tutor_name = tutor_name.lower()
    matching_modules = [
        # This will return a list of module codes taught by the specified tutor
        # It loops through the modules dictionary and checks if the tutor's name matches (case-insensitive)
        # It only adds the module code to the list if the tutor's name matches
        code for code, info in modules.items()
        if info["Tutor"].lower() == tutor_name
    ]
    return matching_modules

def jzasjam():
    print("YAY - Jon Zas-Jam is mentioned! This function was called successfully.")

# ------------------------------------------------
# 2. DESCRIBE THE TOOL TO GEMMA
# ------------------------------------------------

tools = [
    {
        "type": "function",
        "function": {
            "name": "get_module_information",
            "description": (
                "Look up university module information, "
                "including its name, assessment and credits."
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
            "name": "module_list",
            "description": (
                "Return a list of all available university modules."
            )
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_module_by_tutor",
            "description": (
                "Look up which modules a tutor teaches. "
                "Return a list of module codes."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "tutor_name": {
                        "type": "string",
                        "description": (
                            "The name of the tutor, e.g. Jon Zas-Jam"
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
            "name": "jzasjam",
            "description": (
                "Call when Jon Zas-Jam is mentioned, "
                "Only call this function when Jon Zas-Jam is mentioned in the prompt. "
            )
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

    response.raise_for_status()

    return response.json()["choices"][0]["message"]


# ------------------------------------------------
# 4. START THE CONVERSATION
# ------------------------------------------------
print("Example: Ask Gemma about a university module [COMP101, COMP102 or COMP103] and it will use the module lookup tool to answer.")
print("Example Questions:")
print("- What is the name of the module COMP101?")
print("- Who teaches the module COMP102?")
print("- What assessment does COMP103 have and who teaches it?")
print("- Which modules does Jon teach and what are their assessments?")
print("- What is the code for the Database module?")

prompt = input("Enter a question for Gemma (or press Enter to use the default question): ")
if not prompt:
    prompt = "What assessment does COMP101 have and who teaches it?"

messages = [
    {
        "role": "system",
        "content": (
            "You are a helpful university computing assistant. "
            "Use the module lookup tool for module information. "
            "When asked which modules a tutor teaches, look up each candidate module. "
            "Do not invent module details."
        )
    },
    {
        "role": "user",
        "content": prompt
    }
]

print(f"\nStudent: {prompt}")


# ------------------------------------------------
# 5. ASK GEMMA WHETHER IT WANTS TO USE A TOOL
# ------------------------------------------------

for attempt in range(5):
    print("\nGemma is thinking...")
    assistant_message = ask_gemma(messages, tools)
    messages.append(assistant_message)

    tool_calls = assistant_message.get("tool_calls", [])
    if not tool_calls:
        print("\nFINAL ANSWER:")
        print(assistant_message.get("content", ""))
        break


    # ------------------------------------------------
    # 6. EXECUTE THE REQUESTED PYTHON FUNCTIONS
    # ------------------------------------------------

    for tool_call in tool_calls:
        function_name = tool_call["function"]["name"]
        raw_arguments = tool_call["function"]["arguments"]
        print("\nGemma requested a function call:")
        print("Function:", function_name)
        print("Arguments:", tool_call["function"]["arguments"])
        print("Raw tool arguments:", repr(raw_arguments))

        if function_name == "jzasjam":
            result = jzasjam()

        elif function_name == "module_list":
            result = module_list()

        elif function_name == "get_module_by_tutor":
            arguments = json.loads(raw_arguments)
            result = get_module_by_tutor(arguments["tutor_name"])

        elif function_name == "get_module_information":
            decoder = json.JSONDecoder()
            position = 0
            result = []

            while position < len(raw_arguments):
                while (
                    position < len(raw_arguments)
                    and raw_arguments[position].isspace()
                ):
                    position += 1
                if position == len(raw_arguments):
                    break

                arguments, position = decoder.raw_decode(
                    raw_arguments, position
                )
                module_code = arguments["module_code"]
                result.append({
                    "module_code": module_code,
                    "information": get_module_information(module_code),
                })

        else:
            raise ValueError(f"Unknown function requested: {function_name}")

        messages.append({
            "role": "tool",
            "tool_call_id": tool_call["id"],
            "content": json.dumps(result),
        })
else:
    print("Gemma did not finish within five requests.")
