from agents.scraper_agent import search_related_articles

results = search_related_articles(
    "Five killed and foreign hostages seized in militant attack on Pakistan mine",
    max_results=3,
)

print("\nRESEARCH RESULTS")

for article in results:

    print("\n-----------------------------")
    print("Title:", article["title"])
    print("Source:", article["source"])
    print("URL:", article["url"])
    print("Content length:", len(article["content"]))
    print("Content:", article["content"][:500])