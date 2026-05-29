"""
RSS Feed Fetcher
Fetches news articles from RSS feeds across all categories.
"""
import json
import time
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import feedparser
import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


@dataclass
class Article:
    """Represents a single news article."""
    title: str
    description: str
    link: str
    published: Optional[datetime]
    source: str
    category: str
    tier: int = 2
    score: float = 0.0

    # For deduplication — populated after fetch
    clean_title: str = ""

    def __post_init__(self):
        """Clean up fields after creation."""
        # Strip HTML tags from description
        if self.description:
            soup = BeautifulSoup(self.description, "html.parser")
            self.description = soup.get_text(separator=" ", strip=True)
            # Truncate very long descriptions
            if len(self.description) > 500:
                self.description = self.description[:497] + "..."
        else:
            self.description = ""

        # Clean the title for dedup
        self.clean_title = self._clean_text(self.title)

    @staticmethod
    def _clean_text(text: str) -> str:
        """Normalize text for comparison."""
        import re
        text = text.lower().strip()
        text = re.sub(r"[^\w\s]", "", text)  # Remove punctuation
        text = re.sub(r"\s+", " ", text)      # Normalize whitespace
        return text


def _parse_date(entry) -> Optional[datetime]:
    """Extract and parse the published date from a feed entry."""
    for date_field in ("published_parsed", "updated_parsed"):
        parsed = getattr(entry, date_field, None)
        if parsed:
            try:
                return datetime(*parsed[:6], tzinfo=timezone.utc)
            except (ValueError, TypeError):
                continue

    # Try parsing string dates
    for date_str_field in ("published", "updated"):
        date_str = getattr(entry, date_str_field, None)
        if date_str:
            try:
                from email.utils import parsedate_to_datetime
                return parsedate_to_datetime(date_str)
            except (ValueError, TypeError):
                continue

    return None


def fetch_feed(feed_url: str, source_name: str, category: str,
               tier: int, timeout: int = 15, retries: int = 2) -> list[Article]:
    """
    Fetch and parse a single RSS feed.

    Args:
        feed_url: URL of the RSS feed
        source_name: Display name of the source
        category: News category
        tier: Source quality tier (1-5)
        timeout: Request timeout in seconds
        retries: Number of retry attempts

    Returns:
        List of Article objects
    """
    articles = []

    for attempt in range(retries + 1):
        try:
            # Use requests for better timeout handling, then parse
            headers = {
                "User-Agent": "DailyNewsAgent/1.0 (RSS Reader)",
                "Accept": "application/rss+xml, application/xml, text/xml",
            }
            response = requests.get(feed_url, headers=headers, timeout=timeout)
            response.raise_for_status()

            feed = feedparser.parse(response.content)

            if feed.bozo and not feed.entries:
                logger.warning(f"⚠️  Feed error for {source_name}: {feed.bozo_exception}")
                if attempt < retries:
                    time.sleep(2 ** attempt)
                    continue
                return []

            for entry in feed.entries:
                title = getattr(entry, "title", "").strip()
                if not title:
                    continue

                # Get description from multiple possible fields
                description = ""
                for desc_field in ("summary", "description", "content"):
                    val = getattr(entry, desc_field, None)
                    if val:
                        if isinstance(val, list):
                            description = val[0].get("value", "") if val else ""
                        else:
                            description = val
                        break

                link = getattr(entry, "link", "")
                published = _parse_date(entry)

                article = Article(
                    title=title,
                    description=description,
                    link=link,
                    published=published,
                    source=source_name,
                    category=category,
                    tier=tier,
                )
                articles.append(article)

            logger.info(f"✅ {source_name}: fetched {len(articles)} articles")
            return articles

        except requests.exceptions.RequestException as e:
            logger.warning(f"⚠️  Request failed for {source_name} (attempt {attempt + 1}): {e}")
            if attempt < retries:
                time.sleep(2 ** attempt)
            continue
        except Exception as e:
            logger.error(f"❌ Unexpected error for {source_name}: {e}")
            return []

    return articles


def fetch_all_feeds(sources_file: Path) -> dict[str, list[Article]]:
    """
    Fetch articles from all configured RSS feeds.

    Args:
        sources_file: Path to sources.json

    Returns:
        Dictionary mapping category -> list of articles
    """
    with open(sources_file, "r", encoding="utf-8") as f:
        sources = json.load(f)

    all_articles: dict[str, list[Article]] = {}
    total = 0

    for category, feeds in sources.items():
        category_articles = []
        logger.info(f"\n📂 Fetching {category} ({len(feeds)} feeds)...")

        for feed_info in feeds:
            articles = fetch_feed(
                feed_url=feed_info["url"],
                source_name=feed_info["name"],
                category=category,
                tier=feed_info.get("tier", 2),
            )
            category_articles.extend(articles)

        all_articles[category] = category_articles
        total += len(category_articles)
        logger.info(f"   → {category}: {len(category_articles)} articles total")

    logger.info(f"\n📊 Total articles fetched: {total}")
    return all_articles
