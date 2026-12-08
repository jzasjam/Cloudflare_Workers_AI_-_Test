from cloudflare_ai import ask_ai

question = input("Enter a question for the AI (press Enter to use the default question): ")
if not question:
    question = "Explain agentic AI in three sentences."

print("Asking AI...")

answer = ask_ai(question)

print("\nAI RESPONSE:")
print(answer)
