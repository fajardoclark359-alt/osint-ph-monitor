# OSINT PH Monitor

[![GitHub Pages](https://img.shields.io/badge/GitHub%20Pages-live-brightgreen)](https://fajardoclark359-alt.github.io/osint-ph-monitor/)
[![Python](https://img.shields.io/badge/Python-3.11+-blue)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-2.3+-green)](https://flask.palletsprojects.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![GitHub last commit](https://img.shields.io/github/last-commit/fajardoclark359-alt/osint-ph-monitor)](https://github.com/fajardoclark359-alt/osint-ph-monitor/commits)

Philippine news + social media monitoring for **OSAEC** (Online Sexual Abuse and Exploitation of Children), **NVE** (Violent Extremism / Terrorism), and shooting incidents.

> ⚠️ **Authorized security research use only.** Monitor only public sources you own or have explicit written permission to assess. Do not scrape private accounts or bypass authentication.

## 🔗 Links

| Resource | URL |
|----------|-----|
| **GitHub Pages (static site)** | https://fajardoclark359-alt.github.io/osint-ph-monitor/ |
| **Repository** | https://github.com/fajardoclark359-alt/osint-ph-monitor |
| **Issues** | https://github.com/fajardoclark359-alt/osint-ph-monitor/issues |

## 📦 Setup

```bash
# Clone the repository
git clone https://github.com/fajardoclark359-alt/osint-ph-monitor.git
cd osint-ph-monitor

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the news scanner (creates osint_ph_monitor.db)
python3 osint_ph_monitor.py

# Run the Flask dashboard
python3 app.py
# → http://localhost:5000
```

### Enable X/Twitter scraping (optional)

The scanner supports optional X/Twitter scraping via `snscrape` (may be rate-limited):

```bash
python3 osint_ph_monitor.py --twitter
```

## 🗺️ Project structure

```
osint-ph-monitor/
├── app.py                      # Flask web dashboard
├── osint_ph_monitor.py         # News RSS + Twitter scanner
├── requirements.txt            # Python dependencies
├── README.md                   # This file
├── .gitignore
├── osint_ph_monitor.db         # SQLite database (generated, gitignored)
├── docs/                       # GitHub Pages static site
│   ├── index.html              # Landing page
│   └── .nojekyll
├── static/
│   └── css/style.css
├── templates/
│   ├── base.html
│   ├── index.html              # Dashboard
│   └── detail.html             # Article detail
├── .github/
│   └── workflows/
│       └── osint-monitor.yml   # Scheduled scan (every 6 hours)
└── agents/
    ├── __init__.py
    ├── content_analyst.py      # Agent 1: classification + sentiment
    ├── trend_alert_agent.py    # Agent 2: trends + alerts
    └── README.md               # Agent documentation
```

## 🎯 What it does

1. **Reads RSS feeds** from Philippine news sites: Rappler, Philstar, Inquirer, GMA, PNA, SunStar, Manila Bulletin
2. **Filters** articles that mention the Philippines (location filter)
3. **Classifies** articles into **OSAEC** or **NVE_SHOOTING** using keyword matching (English + Tagalog)
4. **Runs sentiment analysis** (TextBlob)
5. **Stores** results in SQLite (`osint_ph_monitor.db`)
6. **Flask dashboard** with filtering, search, article detail view, and AI agent analysis modal
7. **Scheduled scans** via GitHub Actions every 6 hours

## 🤖 AI Agents

| Agent | Purpose |
|-------|---------|
| **Content Analyst** | Classifies articles (OSAEC / NVE_SHOOTING / OTHER), extracts keywords, sentiment, confidence, entities |
| **Trend & Alert** | Detects category spikes, generates alerts (OSAEC ≥3 in 24h = critical, NVE ≥3 = high) |

See [`agents/README.md`](agents/README.md) for usage examples.

## 📊 Output

Results saved to `osint_ph_monitor.db` with columns:

`id, title, link, source, published, category, keywords_matched, sentiment, polarity, subjectivity, scraped_at`

## 🚀 GitHub Actions

A scheduled workflow (`.github/workflows/osint-monitor.yml`) runs the scanner every 6 hours and commits the updated database to `main`.

## 📋 Next steps

- Email / Telegram / Discord webhook alerts for new matches
- Export to CSV/JSON for reporting
- Deeper NLP (spaCy, transformers) for better classification
- Screenshot evidence capture (Playwright/Selenium) for OSINT case files
- Enable GitHub Pages: Settings → Pages → Source: `/docs` folder

## 🛡️ Ethical Use

This tool is for authorized security research and lawful OSINT gathering only. Do not use it to monitor private accounts, scrape behind authentication, or target individuals without consent.
