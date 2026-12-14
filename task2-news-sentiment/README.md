# Task 2 — Business News Scraper + Sentiment Analysis

## What it does
1. Scrapes business headlines from `tribune.com.pk/business` and `profit.pakistantoday.com.pk`
2. Collects 30 unique articles (interleaved so both sources are represented)
3. Scores each one with VADER, extended with a finance-specific word list
4. Aggregates the scores into a verdict on whether the day looks good for business and stock trading
5. Saves the results as CSV and JSON

## Run it

```bash
pip install -r requirements.txt
python main.py
```

## Sample output

```
#   SENTIMENT  SCORE     HEADLINE
1   Positive    0.718    KSE-100 surges to record high as foreign inflows rally
2   Negative   -0.836    Rupee plunges to new low amid dollar shortage
...

SUMMARY
Articles analysed : 30
Positive          : 14
Negative          : 11
Neutral           : 5
Average score     : 0.1076

VERDICT: MILDLY POSITIVE - PROCEED WITH CAUTION
```

## Why a custom finance lexicon

VADER is trained on general English and social media. It does not know that
"rupee **slides**" or "**deficit** widens" are bad financial news — it scores them near
zero. `analyzer.py` extends VADER's lexicon with ~45 finance terms (surge, slump,
devaluation, bullish, default, …) so headlines are scored the way a trader would read them.

## How the verdict is decided

Two signals are combined:

| Signal | Meaning |
|---|---|
| `average` | mean compound score across all 30 articles — how strong the sentiment is |
| `ratio` | `(positive − negative) / total` — how one-sided the day is |

A strong call (GOOD / BAD) needs **both** `average` past ±0.15 and `ratio` past ±0.2.
If only one condition holds, the output is a cautious MILDLY POSITIVE / NEGATIVE.
Otherwise the day is reported as mixed with no clear signal. This avoids calling a
"good day" off three loud headlines when the rest of the page is flat.

## Files
```
scraper.py        Site-specific scrapers + dedupe + merge
analyzer.py       VADER + finance lexicon + verdict logic
main.py           Runner, console table, CSV/JSON export
requirements.txt
```

## Notes
- Both scrapers have a CSS-selector fallback, so a small layout change on either site does not break the run.
- A 1-second delay sits between the two sites to avoid hammering them.
- If a site is unreachable the script prints a warning and continues with whatever it got.
- Output files are named `results_YYYY-MM-DD.csv` / `.json`.
