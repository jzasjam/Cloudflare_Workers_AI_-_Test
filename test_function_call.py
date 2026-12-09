import os
import json
import requests
from dotenv import load_dotenv
from time import sleep
from data.modules_db import modules_db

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
modules = modules_db

# Return a list of all available university modules
def module_list():
    return list(modules.keys())

# Return information about a specific module using its module code
def get_module_information(module_code):

    module_code = module_code.upper()

    # This will return a dictionary containing module information if the module code exists
    if module_code in modules:
        return modules[module_code]

    return {
        "error": f"Module {module_code} was not found."
    }

# Return information about multiple modules
def get_multiple_module_information(module_codes):

    # This will return a list of dictionaries containing module information for each module code provided
    return [
        {
            "module_code": code,
            "information": get_module_information(code)
        }
        for code in module_codes
    ]

# Return a list of module codes taught by a specific tutor
def get_module_by_tutor(tutor_name):
    # Fuzzy name matching for tutor names
    tutor_name = tutor_name.lower()
    matching_modules = [
        # This will return a list of module codes taught by the specified tutor
        # It loops through the modules dictionary and checks if the tutor's name matches (case-insensitive)
        # It only adds the module code to the list if the tutor's name matches
        code for code, info in modules.items()
        if tutor_name in info["Tutor"].lower()
    ]
    return matching_modules

def jzasjam():
    # Just a simple function to demonstrate that it was called when Jon Zas-Jam is mentioned
    print("YAY - Jon Zas-Jam is mentioned! This function was called successfully.")

# ------------------------------------------------
# 2. DESCRIBE THE TOOLS TO GEMMA
# ------------------------------------------------

tools = [
    {
        "type": "function",
        "function": {
            "name": "get_module_information",
            "description": (
                "Look up university module information, "
                "including its name, assessment, tutor, start date, and credits."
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
            "name": "get_multiple_module_information",
            "description": (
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
            "name": "module_list",
            "description": (
                "Return a list of all available university modules."
                "Each module is represented by its code."
                "Code can be used to look up module name, assessment, tutor, start date and credits."
                "If asked which modules a tutor teaches, don't stop at first name match, "
                "return all modules taught by that tutor or tutors with requested name."
                "eg: If asked which modules Jon teaches, return both COMP101 and COMP104."
            )
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_module_by_tutor",
            "description": (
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
            "name": "jzasjam",
            "description": (
                "Call when Jon Zas-Jam is mentioned, "
                "Only call this function when Jon Zas-Jam is mentioned in the prompt "
                "or discovered in a tool call as a result of another function call. "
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

    if not response.ok:
        print("\nCLOUDFLARE ERROR:")
        print("Status:", response.status_code)
        print("Response:", response.text)

        response.raise_for_status()

    return response.json()["choices"][0]["message"]

# ------------------------------------------------
# 3.b HELPER FUNCTION TO DECODE GEMMA TOOL ARGUMENTS
# ------------------------------------------------
def decode_tool_arguments(raw_arguments):

    raw_arguments = raw_arguments.strip()

    if not raw_arguments:
        return []

    # First try standard JSON (object or array)
    try:
        decoded = json.loads(raw_arguments)
        if isinstance(decoded, list):
            return decoded
        return [decoded]
    except json.JSONDecodeError:
        pass

    # If standard JSON fails, try concatenated JSON objects
    decoder = json.JSONDecoder()
    position = 0
    arguments_list = []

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
        arguments_list.append(arguments)
    return arguments_list



# ------------------------------------------------
# 4. MAIN LOOP TO INTERACT WITH GEMMA
# ------------------------------------------------
while True:

    print("\n\n--- GEMMA UNIVERSITY MODULE LOOKUP ---\n")
    print("Ctrl+C to exit at any time.\n")
    # ------------------------------------------------
    # 4a. START THE CONVERSATION: Present examples and ask for a question
    # ------------------------------------------------
    print("Instructions: Ask Gemma about a university module [COMP101, COMP102 or COMP103] and it will use the module lookup tool to answer.")
    print("=================================================")
    print("Example Questions:")
    print("- What is the name of the module COMP101?")
    print("- What assessment does COMP103 have and who teaches it?")
    print("- Who teaches AI and DB?")
    print("- How many credits for db module?")
    print("- Which modules does Jon teach and what are their assessments?")
    print("- Who teaches 20 credit modules?")
    print("- How many tutors teach 20 credit modules?")
    print("- Who teaches programming and how many creds with db together?")
    print("- Which modules begin in Semester 2 and who is teaching?")

    prompt = input("Enter a question for Gemma (or press Enter to use the default question): ")
    if not prompt:
        prompt = "What assessment does COMP101 have and who teaches it?"


    # Set up the initial messages for the conversation with Gemma
    messages = [
        {
            "role": "system",
            "content": (
                "You are a helpful university computing assistant. "
                "Use the module lookup tools for module information. "
                "When looking up one module, use get_module_information. "
                "When looking up multiple modules or tutors, use get_multiple_module_information. "
                "When asked which modules a tutor teaches, use module_list "
                "and look up the relevant module information. "
                "When asked how many tutors match a name, use the tutor lookup "
                "and count the distinct matching tutors."
                "Do not invent module details."
            )
        },
        {
            "role": "user",
            "content": prompt
        }
    ]

    print(f"\n > [QUESTION]: {prompt}")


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
            print(" > " + assistant_message.get("content", ""))
            break

       
        # ------------------------------------------------
        # 6. EXECUTE THE REQUESTED PYTHON FUNCTIONS
        # ------------------------------------------------

        # Save assistant message before tool responses
        messages.append(assistant_message)

        # Execute requested functions
        for tool_call in tool_calls:

            function_name = tool_call["function"]["name"]
            raw_arguments = tool_call["function"]["arguments"]

            print("\nGemma requested a function call:")
            print(" - Function:", function_name)
            print("   - Arguments:", raw_arguments)

            arguments = json.loads(raw_arguments)

            if function_name == "jzasjam":
                result = jzasjam()

            elif function_name == "module_list":
                result = module_list()

            elif function_name == "get_module_by_tutor":
                result = get_module_by_tutor(arguments["tutor_name"])

            elif function_name == "get_module_information":
                result = get_module_information(arguments["module_code"])

            elif function_name == "get_multiple_module_information":
                result = get_multiple_module_information(
                    arguments["module_codes"]
                )

            else:
                raise ValueError(
                    f"Unknown function requested: {function_name}"
                )

            # Return results to Gemma
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call["id"],
                "content": json.dumps(result),
            })

    else:
        print("Gemma did not finish within ten requests.")

    sleep(5)  # Optional: Add a short delay before the next request
