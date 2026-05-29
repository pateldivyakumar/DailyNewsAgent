"""
Article Deduplicator
Removes duplicate/similar news stories using fuzzy string matching.
"""
import logging
from rapidfuzz import fuzz

logger = logging.getLogger(__name__)

# Import from parent — handle both package and direct execution
try:
    from sources.rss_fetcher import Article
except ImportError:
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from sources.rss_fetcher import Article


def deduplicate_articles(articles: list[Article], threshold: int = 75) -> list[Article]:
    """
    Remove duplicate articles using fuzzy title matching.

    Articles are compared by their cleaned titles. When duplicates are found,
    the article from the highest-tier source is kept.

    Args:
        articles: List of articles to deduplicate
        threshold: Fuzzy match score (0-100) above which articles are
                   considered duplicates. Lower = more aggressive dedup.

    Returns:
        Deduplicated list of articles
    """
    if not articles:
        return []

    # Sort by tier (descending) so higher-tier articles are kept
    sorted_articles = sorted(articles, key=lambda a: a.tier, reverse=True)

    unique: list[Article] = []
    seen_titles: list[str] = []

    for article in sorted_articles:
        is_duplicate = False

        for seen_title in seen_titles:
            # Use token_sort_ratio for better matching of reworded titles
            similarity = fuzz.token_sort_ratio(article.clean_title, seen_title)

            if similarity >= threshold:
                is_duplicate = True
                logger.debug(
                    f"   🔄 Duplicate ({similarity}%): "
                    f"'{article.title[:60]}' ≈ existing"
                )
                break

        if not is_duplicate:
            unique.append(article)
            seen_titles.append(article.clean_title)

    removed = len(articles) - len(unique)
    if removed > 0:
        logger.info(f"   🧹 Removed {removed} duplicates (kept {len(unique)})")

    return unique
