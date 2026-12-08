
from image_generation.lib import generate_image


MAX_PROMPT_LENGTH = 1800


def build_prompt(title, summary):
    title = (title or "").strip()
    summary = (summary or "").strip()

    instructions = (
        "Create a realistic editorial news illustration.\n\n"
        "No text, captions, logos, or watermarks.\n"
        "High-quality realistic photography style.\n"
        "Focus on the main event and its important visual subjects.\n"
        "Use an appropriate setting, lighting, and composition.\n\n"
    )

    available_length = MAX_PROMPT_LENGTH - len(instructions) - len(title) - 30

    if available_length < 0:
        title = title[:200]
        available_length = (
            MAX_PROMPT_LENGTH - len(instructions) - len(title) - 30
        )

    visual_summary = summary[:available_length]

    prompt = (
        instructions
        + f"Headline: {title}\n\n"
        + f"Article context: {visual_summary}"
    )

    return prompt[:MAX_PROMPT_LENGTH]


def create_news_image(title, summary):
    prompt = build_prompt(title, summary)

    print(f"🖼️ Image prompt length: {len(prompt)} characters")

    return generate_image(prompt)
