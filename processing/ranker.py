"""
Article Ranker
Scores and ranks articles by importance using multiple signals.
"""
import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

# Import from parent
try:
    from sources.rss_fetcher import Article
except ImportError:
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from sources.rss_fetcher import Article


# Keywords that signal high-importance stories
IMPORTANCE_KEYWORDS = {
    # High impact words (score boost: +3)
    "breaking": 3, "urgent": 3, "exclusive": 3,
    "war": 3, "crisis": 3, "recession": 3, "crash": 3,
    "pandemic": 3, "sanctions": 3, "invasion": 3,
    "assassination": 3, "coup": 3, "emergency": 3,

    # Medium impact words (score boost: +2)
    "announces": 2, "launches": 2, "unveils": 2,
    "acquisition": 2, "merger": 2, "ipo": 2,
    "billion": 2, "trillion": 2, "record": 2,
    "regulation": 2, "ban": 2, "election": 2,
    "summit": 2, "deal": 2, "agreement": 2,
    "ai": 2, "artificial intelligence": 2,
    "federal reserve": 2, "interest rate": 2,
    "inflation": 2, "gdp": 2, "unemployment": 2,

    # Lower impact words (score boost: +1)
    "update": 1, "report": 1, "study": 1,
    "growth": 1, "decline": 1, "rise": 1,
    "partnership": 1, "investment": 1,
    "policy": 1, "reform": 1,
}


def _score_recency(article: Article) -> float:
    """
    Score based on how recent the article is.
    Newer = higher score. Max: 10 points.
    """
    if not article.published:
        return 3.0  # Unknown date gets a neutral score

    now = datetime.now(timezone.utc)
    age_hours = (now - article.published).total_seconds() / 3600

    if age_hours <= 1:
        return 10.0
    elif age_hours <= 3:
        return 9.0
    elif age_hours <= 6:
        return 8.0
    elif age_hours <= 12:
        return 7.0
    elif age_hours <= 24:
        return 5.0
    elif age_hours <= 48:
        return 3.0
    else:
        return 1.0


def _score_source_tier(article: Article) -> float:
    """
    Score based on source quality tier.
    Tier 5 (top) = 10 points, Tier 1 (low) = 2 points.
    """
    return article.tier * 2.0


def _score_keywords(article: Article) -> float:
    """
    Score based on importance keywords in title and description.
    Max: ~10 points (capped).
    """
    text = f"{article.title} {article.description}".lower()
    keyword_score = 0.0

    for keyword, weight in IMPORTANCE_KEYWORDS.items():
        if keyword in text:
            keyword_score += weight

    return min(keyword_score, 10.0)  # Cap at 10


def _score_description_quality(article: Article) -> float:
    """
    Bonus points for articles with substantial descriptions.
    Articles with good descriptions make better report entries.
    """
    desc_len = len(article.description)
    if desc_len >= 200:
        return 3.0
    elif desc_len >= 100:
        return 2.0
    elif desc_len >= 50:
        return 1.0
    return 0.0


def score_article(article: Article) -> float:
    """
    Calculate a composite importance score for an article.

    Scoring weights:
    - Recency:              30% (max 10)
    - Source tier:           30% (max 10)
    - Keyword importance:   30% (max 10)
    - Description quality:  10% (max 3)

    Returns:
        Float score (higher = more important)
    """
    recency = _score_recency(article)
    tier = _score_source_tier(article)
    keywords = _score_keywords(article)
    desc_quality = _score_description_quality(article)

    # Weighted composite score
    total = (
        recency * 0.30 +
        tier * 0.30 +
        keywords * 0.30 +
        desc_quality * 0.10
    )

    return round(total, 2)


def rank_articles(articles: list[Article], top_n: int = 25) -> list[Article]:
    """
    Score and rank articles, returning the top N.

    Args:
        articles: List of articles to rank
        top_n: Number of top articles to return

    Returns:
        Top N articles sorted by importance score (descending)
    """
    if not articles:
        return []

    # Score all articles
    for article in articles:
        article.score = score_article(article)

    # Sort by score descending, then by tier as tiebreaker
    ranked = sorted(
        articles,
        key=lambda a: (a.score, a.tier),
        reverse=True,
    )

    result = ranked[:top_n]

    if result:
        logger.info(
            f"   🏆 Top article: \"{result[0].title[:60]}\" "
            f"(score: {result[0].score}, source: {result[0].source})"
        )

    return result
