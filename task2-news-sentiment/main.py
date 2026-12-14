"""
Business News Sentiment Analyser
--------------------------------
Scrapes 30 business news items from Express Tribune and Profit,
scores each one, and prints a verdict on whether the day looks
good for business and stock trading.

Usage:  python main.py
"""

import csv
import json
from datetime import datetime

from scraper import scrape_all
from analyzer import analyse, verdict

TARGET = 30


def print_table(scored):
    print("\n" + "=" * 100)
    print(f"{'#':<4}{'SENTIMENT':<11}{'SCORE':<10}{'HEADLINE'}")
    print("=" * 100)
    for i, a in enumerate(scored, 1):
        title = a["title"]
        if len(title) > 70:
            title = title[:67] + "..."
        print(f"{i:<4}{a['label']:<11}{a['score']:<10.3f}{title}")
    print("=" * 100)


def print_verdict(v):
    print("\nSUMMARY")
    print("-" * 40)
    print(f"Articles analysed : {v['total']}")
    print(f"Positive          : {v['positive']}")
    print(f"Negative          : {v['negative']}")
    print(f"Neutral           : {v['neutral']}")
    print(f"Average score     : {v['average']}")
    print("-" * 40)
    print(f"VERDICT: {v['verdict']}")
    print(f"Reason : {v['reason']}")
    print("-" * 40)


def save_outputs(scored, v):
    stamp = datetime.now().strftime("%Y-%m-%d")

    with open(f"results_{stamp}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f, fieldnames=["source", "title", "summary", "link", "score", "label"]
        )
        w.writeheader()
        w.writerows(scored)

    with open(f"results_{stamp}.json", "w", encoding="utf-8") as f:
        json.dump({"date": stamp, "summary": v, "articles": scored},
                  f, indent=2, ensure_ascii=False)

    print(f"\nSaved results_{stamp}.csv and results_{stamp}.json")


def main():
    print(f"Business News Sentiment Analyser - {datetime.now():%Y-%m-%d %H:%M}")
    print("-" * 60)

    articles = scrape_all(TARGET)
    print(f"\nTotal unique articles collected: {len(articles)}")

    if not articles:
        print("Nothing was scraped. Check your internet connection or the site layout.")
        return

    scored = analyse(articles)
    v = verdict(scored)

    print_table(scored)
    print_verdict(v)
    save_outputs(scored, v)


if __name__ == "__main__":
    main()
