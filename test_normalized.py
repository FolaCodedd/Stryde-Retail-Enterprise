import os
import json
from groq import Groq
from user_query_analyzer import analyze_user_query

from dotenv import load_dotenv
load_dotenv()


def run_test():
    client = Groq(api_key=os.getenv("GROQ_API_KEY"))

    query = "I want black ripped baggy jeans for men under 80 dollars"

    intent = analyze_user_query(client, query)

    print("\n===== GROQ INTENT OUTPUT =====")
    print(json.dumps(intent, indent=2))


if __name__ == "__main__":
    run_test()
