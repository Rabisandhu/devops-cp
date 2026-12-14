"""
Sentiment analysis + market verdict
-----------------------------------
VADER gives a compound score in [-1, 1] for each headline.
A small finance word list nudges the score, because VADER is trained on
general English and does not know that "rupee slides" is bad news.
"""

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

_vader = SentimentIntensityAnalyzer()

# Domain terms VADER does not score correctly on its own.
FINANCE_LEXICON = {
    # bullish
    "surge": 2.5, "rally": 2.3, "rallies": 2.3, "gains": 2.0, "gain": 2.0,
    "soar": 2.6, "soars": 2.6, "rises": 1.8, "rise": 1.8, "jump": 2.2,
    "jumps": 2.2, "record high": 3.0, "bullish": 2.8, "profit": 1.8,
    "growth": 1.9, "recovery": 1.9, "inflows": 1.7, "upgrade": 2.0,
    "surplus": 1.8, "stimulus": 1.5, "investment": 1.4, "expansion": 1.6,
    # bearish
    "slump": -2.5, "plunge": -2.8, "plunges": -2.8, "crash": -3.0,
    "falls": -1.8, "fall": -1.8, "drop": -1.9, "drops": -1.9,
    "decline": -1.9, "declines": -1.9, "bearish": -2.8, "loss": -2.0,
    "losses": -2.0, "deficit": -2.0, "inflation": -1.8, "recession": -3.0,
    "default": -2.9, "devaluation": -2.6, "downgrade": -2.4,
    "shortage": -2.0, "crisis": -2.7, "layoffs": -2.5, "outflows": -1.7,
    "slowdown": -2.0, "debt": -1.3, "tax hike": -1.8, "strike": -1.6,
}

_vader.lexicon.update(FINANCE_LEXICON)


def score_article(article):
    """Return the article dict with 'score' and 'label' added."""
    text = f"{article['title']}. {article.get('summary', '')}".strip()
    compound = _vader.polarity_scores(text)["compound"]

    if compound >= 0.05:
        label = "Positive"
    elif compound <= -0.05:
        label = "Negative"
    else:
        label = "Neutral"

    scored = dict(article)
    scored["score"] = round(compound, 4)
    scored["label"] = label
    return scored


def analyse(articles):
    return [score_article(a) for a in articles]


def verdict(scored):
    """Aggregate the per-article scores into a single market call."""
    if not scored:
        return {
            "average": 0.0, "positive": 0, "negative": 0, "neutral": 0,
            "total": 0, "verdict": "NO DATA",
            "reason": "No articles were scraped.",
        }

    total = len(scored)
    pos = sum(1 for a in scored if a["label"] == "Positive")
    neg = sum(1 for a in scored if a["label"] == "Negative")
    neu = total - pos - neg
    avg = sum(a["score"] for a in scored) / total

    # Two signals: average strength, and how one-sided the day is.
    ratio = (pos - neg) / total

    if avg >= 0.15 and ratio >= 0.2:
        call = "GOOD DAY FOR BUSINESS AND STOCK TRADING"
        reason = "Clearly positive news flow with positive stories dominating."
    elif avg <= -0.15 and ratio <= -0.2:
        call = "BAD DAY FOR BUSINESS AND STOCK TRADING"
        reason = "Clearly negative news flow with negative stories dominating."
    elif avg > 0.05:
        call = "MILDLY POSITIVE - PROCEED WITH CAUTION"
        reason = "Sentiment leans positive but the signal is weak."
    elif avg < -0.05:
        call = "MILDLY NEGATIVE - PROCEED WITH CAUTION"
        reason = "Sentiment leans negative but the signal is weak."
    else:
        call = "NEUTRAL / MIXED - NO CLEAR SIGNAL"
        reason = "Positive and negative news roughly cancel out."

    return {
        "average": round(avg, 4),
        "positive": pos,
        "negative": neg,
        "neutral": neu,
        "total": total,
        "verdict": call,
        "reason": reason,
    }
