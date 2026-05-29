"""
📰 Daily News Agent — Main Entry Point

Fetches top 100 global news stories from RSS feeds, deduplicates,
ranks by importance, and generates a formatted Word document.

Completely free — no API keys required!

Usage:
    python main.py
    python main.py --output C:\path\to\output\folder
    python main.py --count 50   (top 50 instead of 100)
"""
import argparse
import io
import logging
import os
import sys
import time
from datetime import datetime
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from config import (
    OUTPUT_DIR,
    ARTICLES_PER_CATEGORY,
    CATEGORIES,
    DEDUP_THRESHOLD,
    SOURCES_FILE,
    MAX_ARTICLE_AGE_HOURS,
    EMAIL_ENABLED,
    SENDER_EMAIL,
    SENDER_PASSWORD,
    RECIPIENT_EMAIL,
)
from sources.rss_fetcher import fetch_all_feeds, Article
from processing.deduplicator import deduplicate_articles
from processing.ranker import rank_articles
from output.docx_generator import generate_report
from output.email_sender import send_report_email


def setup_logging(verbose: bool = False):
    """Configure logging for the application."""
    level = logging.DEBUG if verbose else logging.INFO

    # Force UTF-8 output on Windows to support emoji in log messages
    if sys.platform == "win32":
        sys.stdout = io.TextIOWrapper(
            sys.stdout.buffer, encoding="utf-8", errors="replace"
        )
        sys.stderr = io.TextIOWrapper(
            sys.stderr.buffer, encoding="utf-8", errors="replace"
        )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(message)s"))

    logging.basicConfig(
        level=level,
        handlers=[handler],
    )


def filter_old_articles(articles: list[Article],
                        max_age_hours: int) -> list[Article]:
    """Remove articles older than max_age_hours."""
    from datetime import timezone

    now = datetime.now(timezone.utc)
    filtered = []

    for article in articles:
        if article.published is None:
            # Keep articles with unknown dates (they might be recent)
            filtered.append(article)
            continue

        age_hours = (now - article.published).total_seconds() / 3600
        if age_hours <= max_age_hours:
            filtered.append(article)

    removed = len(articles) - len(filtered)
    if removed > 0:
        logging.info(f"   ⏰ Filtered {removed} articles older than {max_age_hours}h")

    return filtered


def run(output_dir: Path = OUTPUT_DIR,
        articles_per_category: int = ARTICLES_PER_CATEGORY,
        verbose: bool = False,
        send_email: bool = True) -> Path:
    """
    Main execution pipeline.

    1. Fetch all RSS feeds
    2. Filter old articles
    3. Deduplicate within each category
    4. Rank and select top N per category
    5. Generate the Word document

    Returns:
        Path to the generated .docx file
    """
    setup_logging(verbose)
    logger = logging.getLogger(__name__)

    start_time = time.time()

    logger.info("=" * 60)
    logger.info("📰 DAILY NEWS AGENT")
    logger.info(f"📅 {datetime.now().strftime('%A, %B %d, %Y — %H:%M')}")
    logger.info("=" * 60)

    # ── Step 1: Fetch ──────────────────────────────────────────
    logger.info("\n🔄 Step 1/4: Fetching news from RSS feeds...")
    all_articles = fetch_all_feeds(SOURCES_FILE)

    total_fetched = sum(len(v) for v in all_articles.values())
    if total_fetched == 0:
        logger.error("❌ No articles fetched! Check your internet connection.")
        sys.exit(1)

    # ── Step 2: Filter old articles ────────────────────────────
    logger.info("\n⏰ Step 2/4: Filtering old articles...")
    for category in all_articles:
        all_articles[category] = filter_old_articles(
            all_articles[category], MAX_ARTICLE_AGE_HOURS
        )

    # ── Step 3: Deduplicate ────────────────────────────────────
    logger.info("\n🧹 Step 3/4: Removing duplicates...")
    for category in all_articles:
        before = len(all_articles[category])
        all_articles[category] = deduplicate_articles(
            all_articles[category], threshold=DEDUP_THRESHOLD
        )
        logger.info(
            f"   {category}: {before} → {len(all_articles[category])} articles"
        )

    # ── Step 4: Rank & Select ──────────────────────────────────
    logger.info("\n🏆 Step 4/4: Ranking articles by importance...")
    ranked_data: dict[str, list[Article]] = {}

    for category in CATEGORIES:
        articles = all_articles.get(category, [])
        ranked = rank_articles(articles, top_n=articles_per_category)
        ranked_data[category] = ranked
        logger.info(f"   {category}: selected top {len(ranked)} articles")

    total_selected = sum(len(v) for v in ranked_data.values())

    # ── Generate Report ────────────────────────────────────────
    logger.info(f"\n📄 Generating Word document ({total_selected} articles)...")
    report_path = generate_report(ranked_data, output_dir)

    # ── Email Report ───────────────────────────────────────────
    if send_email and EMAIL_ENABLED:
        if not SENDER_PASSWORD:
            logger.warning(
                "\n⚠️  Email skipped — no App Password configured!\n"
                "   Set it in config.py (SENDER_PASSWORD) or as an\n"
                "   environment variable: NEWS_GMAIL_APP_PASSWORD\n"
                "   Generate one at: https://myaccount.google.com/apppasswords"
            )
        else:
            logger.info(f"\n📧 Sending report to {RECIPIENT_EMAIL}...")
            article_counts = {cat: len(arts) for cat, arts in ranked_data.items()}
            email_ok = send_report_email(
                report_path=report_path,
                sender_email=SENDER_EMAIL,
                sender_password=SENDER_PASSWORD,
                recipient_email=RECIPIENT_EMAIL,
                article_counts=article_counts,
            )
            if email_ok:
                logger.info("   ✅ Email sent successfully!")
            else:
                logger.error("   ❌ Email delivery failed. Check logs above.")

    elapsed = time.time() - start_time
    logger.info("\n" + "=" * 60)
    logger.info(f"✅ DONE in {elapsed:.1f} seconds!")
    logger.info(f"📁 Report: {report_path}")
    logger.info("=" * 60)

    return report_path


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="📰 Daily News Agent — Generate your daily top news briefing",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python main.py                           # Default: top 100, saved to Documents
    python main.py --output C:\\MyReports     # Custom output folder
    python main.py --count 50                # Top 50 instead of 100
    python main.py --verbose                 # Show debug logs
        """,
    )
    parser.add_argument(
        "--output", "-o",
        type=Path,
        default=OUTPUT_DIR,
        help=f"Output directory for reports (default: {OUTPUT_DIR})",
    )
    parser.add_argument(
        "--count", "-n",
        type=int,
        default=ARTICLES_PER_CATEGORY,
        help=f"Articles per category (default: {ARTICLES_PER_CATEGORY}, total = count × 4)",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose/debug logging",
    )
    parser.add_argument(
        "--no-email",
        action="store_true",
        help="Skip sending the report via email",
    )

    args = parser.parse_args()
    run(
        output_dir=args.output,
        articles_per_category=args.count,
        verbose=args.verbose,
        send_email=not args.no_email,
    )


if __name__ == "__main__":
    main()
