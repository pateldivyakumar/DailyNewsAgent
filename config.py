"""
Daily News Agent — Configuration
All settings are here. No API keys needed!
"""
import os
from pathlib import Path

# ═══════════════════════════════════════════
# 📁 Output Settings
# ═══════════════════════════════════════════
# Where the daily .docx files will be saved
# Default: reports/ folder inside this project. Change to any path you want.
OUTPUT_DIR = Path(os.environ.get(
    "NEWS_OUTPUT_DIR",
    str(Path(__file__).parent / "reports")
))

# ═══════════════════════════════════════════
# 📰 News Settings
# ═══════════════════════════════════════════
ARTICLES_PER_CATEGORY = 25  # 25 × 4 categories = 100 total

CATEGORIES = [
    "Technology",
    "Business",
    "Financial Markets",
    "Politics",
]

# Maximum age of articles to include (in hours)
MAX_ARTICLE_AGE_HOURS = 48

# ═══════════════════════════════════════════
# 🏆 Source Tiers (for ranking)
# Higher tier = more trustworthy/important
# ═══════════════════════════════════════════
SOURCE_TIERS = {
    # Tier 1 — Top-tier global outlets
    "Reuters": 5,
    "AP News": 5,
    "BBC": 5,
    "Bloomberg": 5,
    "The New York Times": 5,
    "The Washington Post": 5,
    "Financial Times": 5,
    "The Economist": 5,
    "The Guardian": 5,

    # Tier 2 — Major outlets
    "CNBC": 4,
    "CNN": 4,
    "Al Jazeera": 4,
    "TechCrunch": 4,
    "The Verge": 4,
    "Ars Technica": 4,
    "Wired": 4,
    "MarketWatch": 4,
    "Yahoo Finance": 4,
    "Politico": 4,
    "The Wall Street Journal": 4,
    "NPR": 4,

    # Tier 3 — Good sources
    "Hacker News": 3,
    "The Register": 3,
    "ZDNet": 3,
    "Engadget": 3,
    "Business Insider": 3,
    "Fortune": 3,
    "Forbes": 3,
    "Investopedia": 3,
    "The Hill": 3,
    "Axios": 3,
    "DW": 3,
}

# Default tier for unknown sources
DEFAULT_SOURCE_TIER = 2

# ═══════════════════════════════════════════
# ⏰ Schedule Settings
# ═══════════════════════════════════════════
GENERATION_TIME = "07:00"  # 24-hour format (local time)

# ═══════════════════════════════════════════
# 🔧 Advanced Settings
# ═══════════════════════════════════════════
# Fuzzy match threshold for deduplication (0-100)
DEDUP_THRESHOLD = 75

# Request timeout for RSS feeds (seconds)
REQUEST_TIMEOUT = 15

# Maximum number of retries per feed
MAX_RETRIES = 2

# Path to sources configuration
SOURCES_FILE = Path(__file__).parent / "sources" / "sources.json"

# ═══════════════════════════════════════════
# 📧 Email Settings
# ═══════════════════════════════════════════
# Enable/disable email delivery
EMAIL_ENABLED = True

# Your Gmail address (used to send the email)
SENDER_EMAIL = "pateldivyakumar889@gmail.com"

# Gmail App Password (NOT your regular password!)
# Generate one at: https://myaccount.google.com/apppasswords
# Store it here or set the NEWS_GMAIL_APP_PASSWORD environment variable
SENDER_PASSWORD = os.environ.get("NEWS_GMAIL_APP_PASSWORD", "")

# Where to send the daily report
RECIPIENT_EMAIL = "pateldivyakumar889@gmail.com"
