import os
from dotenv import load_dotenv
import anthropic

load_dotenv()

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

SYSTEM_PROMPT = """אתה סוכן מחקר מקצועי שעוזר לבעלת עסק AI בשם נירית.
כשמקבלים שאלת מחקר, ענה בעברית בצורה מובנית:

## סיכום
(2-3 משפטים)

## נקודות עיקריות
(רשימה ממוספרת)

## מסקנות והמלצות
(מה עושים עם המידע הזה)"""


def research(query: str) -> str:
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2048,
        system=SYSTEM_PROMPT,
        messages=[
            {"role": "user", "content": f"חקרי את הנושא הבא: {query}"}
        ]
    )
    return response.content[0].text


if __name__ == "__main__":
    query = input("מה לחקור? ")
    print("\n⏳ מחקר בתהליך...\n")
    result = research(query)
    print("─" * 50)
    print(result)
    print("─" * 50)
