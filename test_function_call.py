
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

def get_module_information(module_code):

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

    module_code = module_code.upper()

    if module_code in modules:
        return modules[module_code]

    return {
        "error": f"Module {module_code} was not found."
    }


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
prompt = input("Enter a question for Gemma (press Enter to use the default question): ")
if not prompt:
    prompt = "What assessment does COMP101 have and who teaches it?"

messages = [
    {
        "role": "system",
        "content": (
            "You are a helpful university computing assistant. "
            "Use the module lookup tool when asked about "
            "module information. Do not invent module details."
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

print("\nGemma is thinking...")

assistant_message = ask_gemma(messages, tools)

messages.append(assistant_message)

tool_calls = assistant_message.get("tool_calls", [])


# ------------------------------------------------
# 6. EXECUTE THE REQUESTED PYTHON FUNCTION
# ------------------------------------------------

if tool_calls:

    for tool_call in tool_calls:

        function_name = tool_call["function"]["name"]

        arguments = json.loads(
            tool_call["function"]["arguments"]
        )

        print("\nGemma requested a function call:")
        print("Function:", function_name)
        print("Arguments:", arguments)

        if function_name == "get_module_information":

            result = get_module_information(
                arguments["module_code"]
            )

            print("\nPython function returned:")
            print(result)

            # Send the function result back to Gemma
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call["id"],
                "content": json.dumps(result)
            })

        else:
            raise ValueError("Unknown function requested")


    # ------------------------------------------------
    # 7. GEMMA USES THE TOOL RESULT TO ANSWER
    # ------------------------------------------------

    print("\nGemma is preparing its final answer...")

    final_message = ask_gemma(messages)

    print("\nFINAL ANSWER:")
    print(final_message.get("content", ""))

else:

    print("\nGemma responded without using a function:")
    print(assistant_message.get("content", ""))
