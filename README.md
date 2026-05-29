# 📰 Daily News Agent

> Automated AI-powered news aggregator that curates the **Top 100 global news stories** daily from **167+ RSS feeds** across **6 continents**, generates a premium-designed **PDF report**, and delivers it to your inbox — **100% free, no API keys needed**.

![Python](https://img.shields.io/badge/Python-3.9+-blue?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)
![RSS Feeds](https://img.shields.io/badge/RSS%20Feeds-167+-orange)
![Cost](https://img.shields.io/badge/Cost-Free-brightgreen)

---

## ✨ Features

- 📡 **167+ RSS feeds** from premium sources (BBC, Bloomberg, NYT, Guardian, CNBC, TechCrunch, etc.)
- 🌍 **Global coverage** — USA, UK, Europe, India, Japan, China, Middle East, Africa, Latin America, Pacific
- 🧹 **Smart deduplication** — fuzzy matching removes duplicate stories across sources
- 🏆 **AI ranking** — scores articles by recency, source quality, and keyword relevance
- 📄 **Premium PDF output** — dark banners, colored stat cards, article cards with clickable links
- 📧 **Auto email delivery** — sends to your Gmail inbox with styled HTML body
- ⏰ **Fully automated** — Windows Task Scheduler runs it daily at 7 AM
- 💰 **100% free** — no API keys, no subscriptions, no costs

## 📂 Categories

| Category | Sources | Examples |
|---|---|---|
| 🖥️ **Technology** | 40 feeds | TechCrunch, Wired, Ars Technica, MIT Tech Review, CNET, The Verge |
| 💼 **Business** | 33 feeds | BBC, Forbes, Bloomberg, HBR, Nikkei Asia, Economic Times |
| 📈 **Financial Markets** | 34 feeds | Bloomberg, FT, MarketWatch, CoinDesk, Federal Reserve, IMF |
| 🏛️ **Politics** | 60 feeds | NYT, WashPost, Guardian, Al Jazeera, NHK, France24, SCMP |

## 🚀 Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/pateldivyakumar/DailyNewsAgent.git
cd DailyNewsAgent
pip install -r requirements.txt
```

### 2. Run

```bash
python main.py
```

The report will be saved in the `reports/` folder.

### 3. (Optional) Enable Email Delivery

1. Enable 2-Step Verification on your Gmail: [Security Settings](https://myaccount.google.com/security)
2. Generate an App Password: [App Passwords](https://myaccount.google.com/apppasswords)
3. Set it as an environment variable:

```bash
# Windows
set NEWS_GMAIL_APP_PASSWORD=your-16-char-password

# Linux/Mac
export NEWS_GMAIL_APP_PASSWORD=your-16-char-password
```

4. Update `config.py` with your email addresses:

```python
SENDER_EMAIL = "your-email@gmail.com"
RECIPIENT_EMAIL = "recipient@gmail.com"
```

### 4. (Optional) Automate Daily Runs

**Windows (Task Scheduler):**
```bash
schtasks /create /tn "DailyNewsAgent" /tr "path\to\run_agent.bat" /sc daily /st 07:00
```

**Linux/Mac (Cron):**
```bash
crontab -e
# Add: 0 7 * * * cd /path/to/DailyNewsAgent && python main.py
```

## 📋 CLI Options

```bash
python main.py                    # Full run (100 articles + email)
python main.py --no-email         # Skip email, just generate PDF
python main.py --count 50         # Generate top 50 instead of 100
python main.py --no-email --count 20  # Quick test run
```

## 🏗️ Architecture

```
DailyNewsAgent/
├── main.py              # Entry point & pipeline orchestrator
├── config.py            # Configuration (email, paths, settings)
├── requirements.txt     # Python dependencies
├── run_agent.bat        # Windows Task Scheduler launcher
├── sources/
│   ├── sources.json     # 167 RSS feed definitions
│   └── rss_fetcher.py   # RSS feed parser & article extractor
├── processing/
│   ├── filter.py        # Time-based article filtering
│   ├── dedup.py         # Fuzzy duplicate removal
│   └── ranker.py        # Article importance scoring
├── output/
│   ├── docx_generator.py  # Premium PDF report generator
│   └── email_sender.py    # Gmail SMTP sender
└── reports/             # Generated PDF reports (gitignored)
```

## 📄 Report Design

The generated PDF features:
- 🎨 **Dark navy cover page** with article count stats dashboard
- 📊 **4 colored stat cards** showing per-category article counts
- 📋 **Styled table of contents** with colored category badges
- 🃏 **Article cards** with numbered badges, colored accents, source tags, and clickable links
- 🔗 **Clickable headlines** — click any title to read the full article

## 🤝 Contributing

1. Fork the repository
2. Add new RSS feeds to `sources/sources.json`
3. Submit a pull request

## 📜 License

MIT License — free for personal and commercial use.

---

**Built with ❤️ — Your daily news, curated and delivered automatically.**
