# OSINT PH Monitor

Starter Python tool for monitoring Philippine news sources related to:
- **OSAEC** (Online Sexual Abuse and Exploitation of Children)
- **NVE** (Violent Extremism / Terrorism)
- **Shooting incidents** in the Philippines

## Setup

```bash
cd /home/clark/Projects/osint_ph_monitor
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 osint_ph_monitor.py
```

## What it does

1. Reads RSS feeds from Philippine news sites (Rappler, Philstar, Inquirer, GMA, PNA, SunStar, Manila Bulletin).
2. Filters articles that mention the Philippines (location filter).
3. Classifies articles into **OSAEC** or **NVE_SHOOTING** categories using keyword matching.
4. Runs basic sentiment analysis (TextBlob).
5. Stores new results in SQLite (`osint_ph_monitor.db`) and prints them to console.

## Keywords included

**OSAEC:** OSAEC, online sexual abuse, child exploitation, cybersex trafficking, child pornography, livestream abuse, PNP OSAEC, NBI OSAEC, sa menor, bata, exploitation, CSAM

**NVE / Shooting:** barilan, shooting, embush, patayan, gunman, firearm, mass shooting, active shooter, pembabaril, nagbaril, terorista, terrorism, violent extremism, Maute, Abu Sayyaf, CPP-NPA, CTG, communist terrorist, bombing, IED, extremist, NVE, insurgency, lawless violence, pagbaril, nagpapatay

## Extending to Facebook, TikTok, X

The starter script focuses on news RSS because those are public and don't require login. For Facebook, TikTok, and X:

- **X / Twitter:** Use `snscrape` or the official X API v2. Example: `snscrape twitter-search "OSAEC Philippines since:2024-01-01"`
- **TikTok:** Use `tiktok-scraper` or `snscrape` (limited), or manual Google dorks: `site:tiktok.com OSAEC Philippines`
- **Facebook:** Use Google dorks: `site:facebook.com OSAEC Philippines barilan`, or Facebook Graph API with proper access tokens.

> ⚠️ Authorized use only. Monitor only targets you own or have explicit written permission to assess. Do not scrape private accounts or bypass authentication.

## Output

Results are saved to `osint_ph_monitor.db` with columns:
- id, title, link, source, published, category, keywords_matched, sentiment, polarity, subjectivity, scraped_at

## Next steps you can add

- Scheduled runs via cron or systemd timer
- Email/Telegram/Discord webhook alerts for new matches
- Export to CSV/JSON for reporting
- Deeper NLP (spaCy, transformers) for better classification
- Screenshot evidence capture (Playwright/Selenium) for OSINT case files