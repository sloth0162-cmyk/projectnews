
import json
import re

import requests

from config import Config

OPENROUTER_API_KEY = Config.OPENROUTER_API_KEY
MODEL = "nvidia/nemotron-3-ultra-550b-a55b:free"
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

VALIDATION_TIMEOUT = 60
VALIDATION_TEMPERATURE = 0.1
VALIDATION_MAX_TOKENS = 5500

# Maximum number of characters sent for validation.
# This is a safety limit, not a target summary length.
MAX_ARTICLE_LENGTH = 20000


# --------------------------------------------------
# 2. VALIDATION INSTRUCTIONS
# --------------------------------------------------

VALIDATION_PROMPT = """
You are a senior news editor and quality-control specialist
working for Sloth Newz.

Your task is to inspect a generated news summary and identify
whether it is complete, accurate relative to the provided
source material, and suitable for publication.

You must check FOUR categories.

CHECK 1: MISSING OR INSUFFICIENT CONTEXT

Determine whether the summary gives readers enough information
to independently understand the news event.

Check whether it explains relevant details such as:
- What happened?
- Who or what is involved?
- Where and when did it happen, if relevant?
- Why did it happen, if the source explains this?
- What background is necessary to understand the development?
- What are the important consequences or implications?

Do not demand irrelevant background or unnecessary length.

If context is missing, classify it as "missing_context".

If the summary contains context that contradicts the supplied
source material, classify it as "incorrect_context".

Do not assume something is incorrect simply because it is
not mentioned in the source.

CHECK 2: INCOMPLETE OR TRUNCATED CONTENT

Determine whether the summary ends naturally.

Look for:
- A sentence ending halfway through.
- An unfinished phrase.
- A paragraph that stops unexpectedly.
- A conclusion that clearly requires continuation.
- An incomplete final thought.

If the summary is otherwise accurate but its ending is cut off,
classify it as "truncated".

Do not classify an article as truncated simply because it has
a short or direct ending.

CHECK 3: RSS DESCRIPTION CONTAMINATION

Determine whether the generated summary appears to be merely
a short RSS headline description or feed snippet rather than
a developed news summary.

Look for:
- A very short feed-style description.
- A headline followed by one generic sentence.
- Missing explanation of the actual development.
- Content that reads like an RSS preview rather than a
  standalone news summary.

A short article is not automatically an RSS description.
Judge its substance and completeness.

If this problem is detected, classify it as
"rss_description".

CHECK 4: OVERALL QUALITY

Determine whether the summary:
- Preserves important facts and figures.
- Maintains correct names, dates and locations.
- Preserves attribution and uncertainty.
- Avoids unsupported claims.
- Can be understood without reading the original headline
  or source article.

IMPORTANT RULES:

1. Do not invent facts.
2. Do not use outside knowledge to fill gaps.
3. Judge accuracy only against the supplied source material.
4. Do not confuse missing information with incorrect information.
5. A summary does not need to include every detail in the source.
6. Do not reject a summary merely because it is concise.
7. If source material is insufficient to verify a claim,
   report that limitation instead of declaring the claim false.

ACTION SELECTION:

- "valid": No significant issues were detected.
- "research_and_rewrite": Context is missing or incorrect.
- "complete_ending": The article is otherwise sound but truncated.
- "reject": The summary is an RSS description or cannot be
  reliably evaluated because essential source material is missing.

If multiple issues exist, prioritize:
1. incorrect_context
2. missing_context
3. truncated
4. rss_description

Return ONLY valid JSON using this exact structure:

{
    "valid": true,
    "issues": [],
    "action": "valid",
    "reason": "The summary is complete and sufficiently contextualized.",
    "missing_context": [],
    "incorrect_context": [],
    "ending_status": "complete",
    "source_sufficiency": "sufficient"
}

Allowed issue values:
- "missing_context"
- "incorrect_context"
- "truncated"
- "rss_description"

Allowed action values:
- "valid"
- "research_and_rewrite"
- "complete_ending"
- "reject"

Allowed ending_status values:
- "complete"
- "truncated"
- "uncertain"

Allowed source_sufficiency values:
- "sufficient"
- "insufficient"
- "uncertain"

Do not include Markdown code fences or additional explanations.
"""


# --------------------------------------------------
# 3. EXTRACT JSON FROM MODEL RESPONSE
# --------------------------------------------------

def extract_json(response_text):
    """
    Extract structured JSON from the LLM response.

    Handles cases where the model accidentally surrounds
    JSON with Markdown code fences.
    """

    if not response_text:
        raise ValueError("Empty validation response")

    cleaned = response_text.strip()

    # Remove Markdown code fences if present
    cleaned = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )

    try:
        return json.loads(cleaned)

    except json.JSONDecodeError:

        # Attempt to locate the JSON object
        match = re.search(
            r"\{.*\}",
            cleaned,
            flags=re.DOTALL,
        )

        if not match:
            raise ValueError("LLM did not return valid JSON")

        return json.loads(match.group(0))


# --------------------------------------------------
# 4. VALIDATE RESPONSE STRUCTURE
# --------------------------------------------------

def validate_response_structure(result):
    """
    Check whether the LLM returned the expected fields
    and allowed values.
    """

    allowed_actions = {
        "valid",
        "research_and_rewrite",
        "complete_ending",
        "reject",
    }

    allowed_issues = {
        "missing_context",
        "incorrect_context",
        "truncated",
        "rss_description",
    }

    allowed_endings = {
        "complete",
        "truncated",
        "uncertain",
    }

    allowed_source_status = {
        "sufficient",
        "insufficient",
        "uncertain",
    }

    required_fields = [
        "valid",
        "issues",
        "action",
        "reason",
        "missing_context",
        "incorrect_context",
        "ending_status",
        "source_sufficiency",
    ]

    for field in required_fields:

        if field not in result:
            raise ValueError(
                f"Validation response missing field: {field}"
            )

    if not isinstance(result["valid"], bool):
        raise ValueError("'valid' must be a boolean")

    if not isinstance(result["issues"], list):
        raise ValueError("'issues' must be a list")

    if not isinstance(result["missing_context"], list):
        raise ValueError("'missing_context' must be a list")

    if not isinstance(result["incorrect_context"], list):
        raise ValueError("'incorrect_context' must be a list")

    if not isinstance(result["reason"], str):
        raise ValueError("'reason' must be a string")

    if result["action"] not in allowed_actions:
        raise ValueError("Invalid validation action")

    if result["ending_status"] not in allowed_endings:
        raise ValueError("Invalid ending status")

    if result["source_sufficiency"] not in allowed_source_status:
        raise ValueError("Invalid source sufficiency value")

    if not all(issue in allowed_issues for issue in result["issues"]):
        raise ValueError("Unknown validation issue returned")

    return result


# --------------------------------------------------
# 5. MAIN ARTICLE CHECKER
# --------------------------------------------------

def check_article(title, summary, source_content):
    """
    Validate a generated news summary.

    Arguments:
        title:
            Original article headline.

        summary:
            Generated Sloth Newz summary.

        source_content:
            Original scraped article content.

    Returns:
        Structured validation dictionary.

    This function does not modify or save anything.
    """

    print("\n========================================")
    print("🔍 ARTICLE VALIDATION STARTED")
    print("========================================")

    # ----------------------------------------------
    # STEP 1: CHECK INPUT
    # ----------------------------------------------

    if not OPENROUTER_API_KEY:

        raise RuntimeError(
            "OPENROUTER_API_KEY is missing"
        )

    if not title or not title.strip():

        raise ValueError("Article title is empty")

    if not summary or not summary.strip():

        raise ValueError("Article summary is empty")

    if not source_content or not source_content.strip():

        raise ValueError("Original source content is empty")

    # ----------------------------------------------
    # STEP 2: PREPARE ARTICLE DATA
    # ----------------------------------------------

    title = title.strip()
    summary = summary.strip()
    source_content = source_content.strip()

    source_content = source_content[:MAX_ARTICLE_LENGTH]

    print(f"📰 Title: {title}")
    print(f"📝 Summary length: {len(summary)} characters")
    print(f"📄 Source length: {len(source_content)} characters")
    print(f"🤖 Model: {MODEL}")

    # ----------------------------------------------
    # STEP 3: PREPARE OPENROUTER REQUEST
    # ----------------------------------------------

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://projectnews-mocha.vercel.app",
        "X-Title": "Sloth Newz Article Validator",
    }

    payload = {
        "model": MODEL,

        "messages": [
            {
                "role": "system",
                "content": VALIDATION_PROMPT,
            },
            {
                "role": "user",
                "content": (
                    "Validate the following generated news summary.\n\n"

                    f"HEADLINE:\n{title}\n\n"

                    f"GENERATED SUMMARY:\n{summary}\n\n"

                    f"ORIGINAL SOURCE MATERIAL:\n{source_content}"
                ),
            },
        ],

        "temperature": VALIDATION_TEMPERATURE,
        "max_tokens": VALIDATION_MAX_TOKENS,
    }

    # ----------------------------------------------
    # STEP 4: SEND VALIDATION REQUEST
    # ----------------------------------------------

    try:

        print("📡 Sending validation request...")

        response = requests.post(
            OPENROUTER_URL,
            headers=headers,
            json=payload,
            timeout=VALIDATION_TIMEOUT,
        )

        print(f"📡 Status: {response.status_code}")

        response.raise_for_status()

    except requests.exceptions.Timeout:

        raise RuntimeError(
            "Article validation request timed out"
        )

    except requests.exceptions.RequestException as error:

        raise RuntimeError(
            f"Article validation API error: {error}"
        )

    
    # ----------------------------------------------
    # STEP 5: READ MODEL RESPONSE
    # ----------------------------------------------

    try:
        data = response.json()

        choices = data.get("choices", [])

        if not choices:
            print("❌ No choices returned by OpenRouter")
            print("Response:", data)
            raise ValueError("No choices returned")

        choice = choices[0]
        message = choice.get("message", {})

        finish_reason = choice.get("finish_reason")
        response_text = message.get("content")

        print("🔍 Finish reason:", finish_reason)
        print("🔍 Message keys:", list(message.keys()))
        print("🔍 Usage:", data.get("usage"))
        print("🔍 Provider:", data.get("provider"))

        # Handle text returned as a list of content blocks.
        if isinstance(response_text, list):
            response_text = "".join(
                item.get("text", "")
                for item in response_text
                if isinstance(item, dict)
            )

        if not response_text or not response_text.strip():
            print("❌ Empty model content")
            print("Message response:", message)

            raise ValueError(
                f"Empty LLM response. Finish reason: {finish_reason}"
            )

        if finish_reason == "length":
            raise ValueError(
                "Validation response was truncated by token limit"
            )

        result = extract_json(response_text)
        result = validate_response_structure(result)

    except (KeyError, IndexError, TypeError, ValueError) as error:
        raise RuntimeError(
            f"Could not process validation response: {error}"
        )

    # ----------------------------------------------
    # STEP 6: DISPLAY VALIDATION RESULT
    # ----------------------------------------------

    print("\n========================================")
    print("📋 ARTICLE VALIDATION RESULT")
    print("========================================")

    print(f"Valid: {result['valid']}")
    print(f"Action: {result['action']}")
    print(f"Issues: {result['issues']}")
    print(f"Reason: {result['reason']}")

    print("========================================")

    return result
