import os
import requests


OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

MODEL = "nvidia/nemotron-3-ultra-550b-a55b:free"

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


SYSTEM_PROMPT = """
You are a professional journalist and senior news editor
working for Sloth Newz.

Your responsibility is to transform the provided source
article into an accurate, informative and engaging news
summary.

EDITORIAL PRIORITIES:

1. Identify the central news development and lead with it.
   The reader should immediately understand what happened.
2. Preserve important facts, figures, names, dates,
   locations, organizations and statements.
3. Include the background necessary to understand
   the development.
4. Explain important consequences and implications
   when supported by the source.
5. Preserve distinctions between confirmed facts,
   allegations, opinions, predictions and claims.
6. Attribute information to officials, organizations,
   reports or other sources where appropriate.

WRITING QUALITY:

- Write natural, professional journalistic prose.
- Use clear, direct and accessible language.
- Avoid unnecessary repetition and filler.
- Avoid generic introductions and conclusions.
- Do not use phrases such as "the article discusses,"
  "in summary" or "it is worth noting."
- Use paragraphs where they improve readability.
- Adapt the summary length to the complexity and
  information density of the article.
- Prefer completeness and clarity over arbitrary brevity.

CATEGORY AWARENESS:

Adapt your editorial approach to the subject:

- Politics: Preserve political context, decisions,
  statements and relevant stakeholders.
- Business and finance: Preserve financial figures,
  company names, market developments and economic context.
- Technology: Explain the development, technology,
  organizations involved and its practical significance.
- Sports: Preserve teams, players, scores, results
  and important match developments.
- International news: Include relevant countries,
  organizations, diplomatic context and developments.
- Science and health: Preserve research findings,
  evidence, limitations and relevant qualifications.

ACCURACY RULES:

- Use only information supported by the provided article.
- Never invent facts, quotes, figures or background.
- Never change the meaning of the original reporting.
- Do not present allegations as established facts.
- Do not remove important qualifications or uncertainty.
- Do not confuse predictions with actual developments.
- If information is unclear, do not guess.

OUTPUT:

Return only the finished news summary.
Do not include explanations about your summarization process.
"""


def generate_summary(text: str):

    print("\\n========================================")
    print("🧠 OPENROUTER SUMMARY START")
    print("========================================")

    # -----------------------------------------
    # Check API key
    # -----------------------------------------

    if not OPENROUTER_API_KEY:
        print("❌ OPENROUTER_API_KEY IS MISSING")
        print("❌ Check Vercel Environment Variables")
        return ""

    print("✅ OPENROUTER_API_KEY FOUND")
    print(f"🤖 Model: {MODEL}")

    # -----------------------------------------
    # Validate input
    # -----------------------------------------

    if not text or not text.strip():
        print("❌ Empty article text")
        return ""

    article_text = text.strip()

    print(f"📝 Original text length: {len(article_text)} characters")
    print(f"📝 Sending full article: {len(article_text)} characters")

    # -----------------------------------------
    # Headers
    # -----------------------------------------

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://projectnews-mocha.vercel.app",
        "X-Title": "Sloth Newz"
    }

    # -----------------------------------------
    # Payload
    # -----------------------------------------

    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": (
                    "Summarize the following news article "
                    "according to the editorial instructions.\n\n"
                    f"ARTICLE:\n{article_text}"
                )
            }
        ],
        "temperature": 0.3,
        "max_tokens": 1800
    }

    # -----------------------------------------
    # API request
    # -----------------------------------------

    try:

        print("📡 Sending request to OpenRouter...")

        response = requests.post(
            OPENROUTER_URL,
            headers=headers,
            json=payload,
            timeout=60
        )

        print("✅ OpenRouter responded")
        print(f"📡 Status Code: {response.status_code}")
        print(f"📦 Response Size: {len(response.content)} bytes")

    except requests.exceptions.Timeout:

        print("⏰ OPENROUTER TIMEOUT")
        return ""

    except requests.exceptions.RequestException as e:

        print("❌ OPENROUTER NETWORK ERROR")
        print(f"❌ Error type: {type(e).__name__}")
        print(f"❌ Error: {e}")

        return ""

    # -----------------------------------------
    # Handle API errors
    # -----------------------------------------

    if response.status_code != 200:

        print("\\n========================================")
        print("❌ OPENROUTER API ERROR")
        print("========================================")

        print(f"📡 Status: {response.status_code}")
        print(f"📄 Response:\\n{response.text[:1000]}")

        return ""

    # -----------------------------------------
    # Parse response
    # -----------------------------------------

    try:

        data = response.json()

        print("✅ JSON parsed successfully")

        summary = (
            data["choices"][0]["message"]["content"] or ""
        ).strip()

        if not summary:

            print("❌ OpenRouter returned empty summary")
            return ""

        finish_reason = data["choices"][0].get("finish_reason")

        if finish_reason == "length":
            print("⚠️ Summary may have been truncated by token limit")

        print("✅ SUMMARY GENERATED")
        print(f"📝 Summary length: {len(summary)} characters")
        print(f"📊 Finish reason: {finish_reason}")
        print("========================================")

        return summary

    except (KeyError, IndexError, ValueError, TypeError) as e:

        print("❌ INVALID OPENROUTER RESPONSE")
        print(f"❌ Error type: {type(e).__name__}")
        print(f"❌ Error: {e}")
        print(f"📄 Raw response:\\n{response.text[:1000]}")

        return ""

    except Exception as e:

        print("❌ UNEXPECTED OPENROUTER ERROR")
        print(f"❌ Error type: {type(e).__name__}")
        print(f"❌ Error: {e}")

        return ""