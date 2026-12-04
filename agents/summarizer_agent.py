import re
from services.llm_utils import generate_summary

MAX_INPUT_CHARS = 14000
MIN_INPUT_CHARS = 80


def _prepare_content(content: str) -> str:
    """
    Normalize whitespace and truncate safely at a sentence boundary
    so long scraped articles fit cleanly within LLM context limits.
    """
    cleaned = " ".join(content.split())
    if len(cleaned) <= MAX_INPUT_CHARS:
        return cleaned

    truncated = cleaned[:MAX_INPUT_CHARS]
    last_period = truncated.rfind(". ")
    if last_period > MAX_INPUT_CHARS * 0.7:
        return truncated[: last_period + 1]
    return truncated


def _clean_summary_output(raw_summary: str) -> str:
    """
    Strip accidental prefixes or markdown wrappers returned by the LLM.
    """
    text = raw_summary.strip()
    text = re.sub(r"^(summary|news summary|headline)\s*:\s*", "", text, flags=re.IGNORECASE)
    return text.strip()


def summarize_text(content: str, title: str = "", source: str = "") -> str:
    """
    Generate an accurate, well-structured journalistic news summary
    using the editorial guidelines for Sloth Newz.
    """
    print("🧠 SUMMARIZER: Starting...")

    if not content or len(content.strip()) < MIN_INPUT_CHARS:
        print("⚠️ SUMMARIZER: Content too short or empty to summarize")
        return ""

    prepared_content = _prepare_content(content)
    print(f"📝 Input content length: {len(prepared_content)} characters")

    context_header = ""
    if title:
        context_header += f"Headline: {title.strip()}\n"
    if source:
        context_header += f"Source: {source.strip()}\n"

    prompt = f"""You are a professional journalist and senior news editor working for Sloth Newz.
Transform the provided source article into an accurate, informative, and engaging news summary.

EDITORIAL PRIORITIES:
1. Lead immediately with the central news development (who, what, where, when, and why it matters).
2. Preserve key facts, figures, names, dates, locations, and direct statements.
3. Include concise background context needed to understand the story.
4. Explain concrete consequences or implications when explicitly supported by the source.
5. Clearly distinguish confirmed facts from allegations, opinions, projections, or claims.
6. Attribute statements and data to the specific officials, organizations, or reports cited.

STRUCTURE & STYLE:
- Write 2 to 4 crisp, readable paragraphs (scale length to the article's depth).
- Use clear, direct journalistic prose with zero filler or repetition.
- Do NOT start with meta-phrases like "This article discusses", "According to the text", or "In summary".
- Do NOT include a title header or bullet lists unless presenting complex multi-part figures.

ACCURACY RULES:
- Never invent facts, quotes, numbers, or external context.
- Never present unverified claims as established facts.
- If details are ambiguous in the source, do not speculate.

OUTPUT:
Return ONLY the finished news summary text.

{context_header}
SOURCE ARTICLE:
{prepared_content}
"""

    try:
        raw_summary = generate_summary(prompt)

        if not raw_summary or not raw_summary.strip():
            print("⚠️ SUMMARIZER: Returned empty summary")
            return ""

        summary = _clean_summary_output(raw_summary)

        print("✅ SUMMARIZER: Success")
        print(f"📝 Summary length: {len(summary)} characters")
        return summary

    except Exception as e:
        print("❌ SUMMARIZER: FAILED")
        print(f"❌ Error type: {type(e).__name__}")
        print(f"❌ Error: {e}")
        return ""