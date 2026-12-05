from pipeline.article_check import check_article
from pipeline.article_updater import update_article

# Use an actual article from your existing pipeline
title = "Your article headline"
summary = "Your generated Sloth Newz summary"
source_content = """
From 'Signalgate' to White House press secretary: Who is Trump's new spokesman Mike Waltz?

S Ambassador to the United Nations Mike Waltz has been named Donald Trump's new White House press secretary, the president announced Friday. The appointment comes seven weeks after conservative commentator Katie Zacharia resigned following a five-day tenure in the role. Waltz, 52, is slated to assume the position on January 1; it remains unclear who will handle press duties until then. A retired Army colonel and former Green Beret with 27 years of service, Waltz served as Trump's national security adviser for 101 days in early 2025 before being removed over the "Signalgate" incident. He mistakenly added *The Atlantic* editor-in-chief Jeffrey Goldberg to a Signal group chat where senior officials, including Defense Secretary Pete Hegseth and Vice President J.D. Vance, were coordinating military strikes in Yemen. Waltz acknowledged responsibility, calling the episode "embarrassing," and was subsequently reassigned as UN ambassador. Before joining the administration, Waltz represented Florida's 6th congressional district for three terms, succeeding Ron DeSantis. He built a reputation as a leading China hawk, describing the U.S. as engaged in a "cold war" with the Chinese Communist Party and leading an unsuccessful 2021 resolution to boycott the Beijing Winter Olympics. He also served as a defense policy director and counterterrorism adviser in the George W. Bush administration. As UN ambassador, Waltz has spearheaded a "Munga" (Make the United Nations Great Again) initiative focused on cutting what he terms "wasteful spending" at the world body. He is married to Julia Nesheiwat, a former Army intelligence officer and homeland security adviser in the first Trump administration
"""
 
# Step 1: Check the article
validation = check_article(
    title,
    summary,
    source_content,
)

print("\nVALIDATION:", validation)

# Step 2: Repair only when required
if validation["action"] in (
    "research_and_rewrite",
    "complete_ending",
):
    updated_summary = update_article(
        title,
        summary,
        source_content,
        validation,
    )

    print("\nUPDATED SUMMARY:")
    print(updated_summary)

else:
    print("\nNo repair required.")