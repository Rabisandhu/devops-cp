"""
Business news scraper
---------------------
Collects headlines from:
  * https://tribune.com.pk/business
  * https://profit.pakistantoday.com.pk

Each article is returned as a dict: {source, title, summary, link}
"""

import re
import time
import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/122.0 Safari/537.36"
    )
}

TIMEOUT = 20

# Sidebar / "trending" widgets append this to the headline text.
# Those stories come from other sections (sports, politics) so we drop them.
UPDATED_SUFFIX = re.compile(r"Updated\s+.*?ago\s*$", re.IGNORECASE)


def _get_soup(url):
    res = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    res.raise_for_status()
    return BeautifulSoup(res.text, "html.parser")


def _clean(text):
    return UPDATED_SUFFIX.sub("", text).strip()


def _is_sidebar_item(text):
    """Trending-widget items carry an 'Updated N hours ago' tail."""
    return bool(UPDATED_SUFFIX.search(text))


def scrape_tribune(limit=20):
    """Express Tribune business section."""
    articles = []
    try:
        soup = _get_soup("https://tribune.com.pk/business")
    except Exception as exc:
        print(f"  [!] Tribune failed: {exc}")
        return articles

    for block in soup.select("div.horiz-news3-caption"):
        a = block.find("a")
        if not a:
            continue

        raw = a.get_text(strip=True)
        if not raw or _is_sidebar_item(raw):
            continue          # skip trending/sports widget entries

        title = _clean(raw)
        if len(title) < 15:
            continue

        summary_el = block.find("p")
        summary = summary_el.get_text(strip=True) if summary_el else ""

        articles.append({
            "source": "Express Tribune",
            "title": title,
            "summary": summary,
            "link": a.get("href", ""),
        })
        if len(articles) >= limit:
            break

    # Fallback: harvest story links directly if the layout changed.
    if not articles:
        for a in soup.select("a[href*='/story/']"):
            raw = a.get_text(strip=True)
            if _is_sidebar_item(raw):
                continue
            title = _clean(raw)
            if len(title) < 25:
                continue
            articles.append({
                "source": "Express Tribune",
                "title": title,
                "summary": "",
                "link": a.get("href", ""),
            })
            if len(articles) >= limit:
                break

    return articles


# Profit uses date-based WordPress permalinks:
#   https://profit.pakistantoday.com.pk/2026/12/15/some-slug/
PROFIT_ARTICLE_RE = re.compile(r"profit\.pakistantoday\.com\.pk/\d{4}/\d{2}/\d{2}/")


def scrape_profit(limit=20):
    """
    Profit by Pakistan Today.

    The theme's class names change often, so instead of relying on them we
    harvest every anchor whose href matches Profit's dated permalink pattern
    and whose text is long enough to be a headline. This survives redesigns.
    """
    articles = []
    try:
        soup = _get_soup("https://profit.pakistantoday.com.pk")
    except Exception as exc:
        print(f"  [!] Profit failed: {exc}")
        return articles

    seen_links = set()

    for a in soup.find_all("a", href=True):
        href = a["href"]
        if not PROFIT_ARTICLE_RE.search(href):
            continue

        title = a.get_text(strip=True)
        if len(title) < 25:          # skip "Read more", image-only links, tags
            continue

        if href in seen_links:
            continue
        seen_links.add(href)

        articles.append({
            "source": "Profit (Pakistan Today)",
            "title": title,
            "summary": "",
            "link": href,
        })
        if len(articles) >= limit:
            break

    # Fallback: older theme markup with entry-title headings.
    if not articles:
        for h in soup.select("h2.entry-title, h3.entry-title, h2 a, h3 a"):
            a = h if h.name == "a" else h.find("a")
            if not a:
                continue
            title = a.get_text(strip=True)
            if len(title) < 25:
                continue
            articles.append({
                "source": "Profit (Pakistan Today)",
                "title": title,
                "summary": "",
                "link": a.get("href", ""),
            })
            if len(articles) >= limit:
                break

    return articles


def _dedupe(articles):
    seen, out = set(), []
    for a in articles:
        key = a["title"].lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(a)
    return out


def scrape_all(target=30):
    """Scrape both sources and return up to `target` unique articles."""
    print("Scraping Express Tribune ...")
    tribune = scrape_tribune(limit=target)
    print(f"  -> {len(tribune)} articles")

    time.sleep(1)   # be polite to the server

    print("Scraping Profit (Pakistan Today) ...")
    profit = scrape_profit(limit=target)
    print(f"  -> {len(profit)} articles")

    # Interleave so the final 30 are not all from one site.
    merged = []
    for i in range(max(len(tribune), len(profit))):
        if i < len(tribune):
            merged.append(tribune[i])
        if i < len(profit):
            merged.append(profit[i])

    return _dedupe(merged)[:target]


if __name__ == "__main__":
    for i, art in enumerate(scrape_all(30), 1):
        print(f"{i:2}. [{art['source']}] {art['title']}")
