#!/usr/bin/env python3
"""
OSINT PH Monitor - Philippine news + social media monitoring
Focus: OSAEC, shooting incidents, NVE (violent extremism) in the Philippines
Sources: RSS news feeds + X/Twitter (via snscrape)

Authorized security research use only. Target only public sources you
have permission to monitor.
"""

import sqlite3
import re
import sys
import os
import argparse
import contextlib
import signal
from datetime import datetime, timezone
import feedparser
import requests
from bs4 import BeautifulSoup
from dateutil import parser as dateparser
from textblob import TextBlob
import snscrape.modules.twitter as sntwitter

DB_PATH = "osint_ph_monitor.db"

# --- CONFIGURATION ---
PH_NEWS_FEEDS = [
    # Rappler
    "https://www.rappler.com/rss/all",
    # Philstar
    "https://www.philstar.com/rss/headlines",
    # Inquirer
    "https://newsinfo.inquirer.net/feed/",
    # GMA News
    "https://www.gmanetwork.com/news/rss",
    # PNA (Philippine News Agency)
    "https://www.pna.gov.ph/articles/rss",
    # SunStar
    "https://www.sunstar.com.ph/rss",
    # Manila Bulletin
    "https://mb.com.ph/feed/",
]

# --- X / TWITTER SEARCH QUERIES (snscrape syntax) ---
TWITTER_QUERIES = [
    "OSAEC Philippines",
    "online sexual abuse Philippines",
    "child exploitation Philippines",
    "barilan Philippines",
    "shooting Philippines",
    "NBI OSAEC",
    "PNP OSAEC",
    "Maute",
    "Abu Sayyaf",
    "violent extremism Philippines",
]

TWITTER_MAX_RESULTS = 30  # per query

# --- KEYWORDS (English + Tagalog / Taglish) ---
KEYWORDS_OSAEC = [
    "OSAEC",
    "online sexual abuse",
    "child exploitation",
    "cybersex trafficking",
    "child pornography",
    "livestream abuse",
    "PNP OSAEC",
    "NBI OSAEC",
    "sa menor",
    "bata",
    "exploitation",
    "child sexual abuse",
    "CSAM",
    "online child sexual exploitation",
]

KEYWORDS_NVE_SHOOTING = [
    "barilan",
    "shooting",
    "embush",
    "patayan",
    "gunman",
    "firearm",
    "mass shooting",
    "active shooter",
    "pembabaril",
    "nagbaril",
    "terorista",
    "terrorism",
    "violent extremism",
    "Maute",
    "Abu Sayyaf",
    "CPP-NPA",
    "CTG",
    "communist terrorist",
    "bombing",
    "IED",
    "extremist",
    "NVE",
    "insurgency",
    "lawless violence",
    "pagbaril",
    "nagpapatay",
    "killer",
]

LOCATION_FILTER = [
    "Philippines", "Pilipinas", "Manila", "Cebu", "Davao", "Quezon City",
    "Luzon", "Visayas", "Mindanao", "PH", "Barangay", "Pulisya", "PNP",
    "NBI", "AFP", "Philippine National Police",
]

KEYWORD_CATEGORIES = {
    "OSAEC": KEYWORDS_OSAEC,
    "NVE_SHOOTING": KEYWORDS_NVE_SHOOTING,
}


def init_db(conn):
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            link TEXT UNIQUE NOT NULL,
            source TEXT,
            published TEXT,
            category TEXT,
            keywords_matched TEXT,
            sentiment TEXT,
            polarity REAL,
            subjectivity REAL,
            scraped_at TEXT
        )
    """)
    conn.commit()


def _kw_regex(kw):
    """Build a word-boundary regex for a keyword (supports multi-word phrases)."""
    return re.compile(r'\b' + re.escape(kw.lower()) + r'\b')


def classify(text):
    """Return (category, list of matched keywords) using word-boundary matching."""
    text_lower = text.lower()
    matched = []
    category = None

    for cat, kws in KEYWORD_CATEGORIES.items():
        for kw in kws:
            if _kw_regex(kw).search(text_lower):
                matched.append(kw)
                if category is None:
                    category = cat

    return category, matched


def is_ph_related(text):
    text_lower = text.lower()
    return any(_kw_regex(loc).search(text_lower) for loc in LOCATION_FILTER)


def get_sentiment(text):
    blob = TextBlob(text)
    polarity = round(blob.sentiment.polarity, 3)
    subjectivity = round(blob.sentiment.subjectivity, 3)

    if polarity > 0.1:
        sentiment = "Positive"
    elif polarity < -0.1:
        sentiment = "Negative"
    else:
        sentiment = "Neutral"

    return sentiment, polarity, subjectivity


def clean_html(raw_html):
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "html.parser")
    return soup.get_text(separator=" ", strip=True)


def fetch_feed(feed_url):
    print(f"[+] Fetching: {feed_url}")
    try:
        parsed = feedparser.parse(feed_url)
        return parsed.entries
    except Exception as e:
        print(f"[-] Error fetching {feed_url}: {e}")
        return []


@contextlib.contextmanager
def _suppress_stderr():
    """Suppress snscrape's noisy internal stderr output."""
    old_stderr = sys.stderr
    sys.stderr = open(os.devnull, "w")
    try:
        yield
    finally:
        sys.stderr.close()
        sys.stderr = old_stderr


def scrape_twitter(query, max_results=TWITTER_MAX_RESULTS):
    """Scrape X/Twitter posts using snscrape. Returns list of dicts."""
    results = []
    try:
        scraper = sntwitter.TwitterSearchScraper(query)
        with _suppress_stderr():
            for i, tweet in enumerate(scraper.get_items()):
                if i >= max_results:
                    break
                results.append({
                    "title": tweet.content[:200],
                    "link": f"https://x.com/i/web/status/{tweet.id}",
                    "source": "twitter.com",
                    "published": tweet.date.isoformat() if tweet.date else datetime.now(timezone.utc).isoformat(),
                    "raw_text": tweet.content,
                    "username": tweet.user.username if tweet.user else "unknown",
                })
    except Exception as e:
        print(f"[-] Twitter blocked/rate-limited for '{query}': {e}")
    return results


def process_entry(entry, source_name):
    # Twitter posts have raw_text; RSS entries have title/summary
    title = clean_html(entry.get("title", ""))
    link = entry.get("link", "")
    summary = clean_html(entry.get("summary", "")) or clean_html(entry.get("description", ""))
    published = entry.get("published", "") or entry.get("updated", "")

    raw_text = entry.get("raw_text", "")
    if raw_text and not summary:
        summary = clean_html(raw_text)
        title = clean_html(raw_text[:200])

    full_text = f"{title} {summary}"

    # Only keep PH-related
    if not is_ph_related(full_text):
        return None

    category, matched = classify(full_text)
    if category is None:
        return None

    sentiment, polarity, subjectivity = get_sentiment(full_text)

    try:
        pub_dt = dateparser.parse(published) if published else datetime.utcnow()
        published_iso = pub_dt.isoformat()
    except Exception:
        published_iso = datetime.now(timezone.utc).isoformat()

    scraped_at = datetime.now(timezone.utc).isoformat()

    return {
        "title": title,
        "link": link,
        "source": source_name,
        "published": published_iso,
        "category": category,
        "keywords_matched": ", ".join(matched),
        "sentiment": sentiment,
        "polarity": polarity,
        "subjectivity": subjectivity,
        "scraped_at": scraped_at,
    }


def save_article(conn, article):
    cur = conn.cursor()
    try:
        cur.execute("""
            INSERT OR IGNORE INTO articles
            (title, link, source, published, category, keywords_matched,
             sentiment, polarity, subjectivity, scraped_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            article["title"], article["link"], article["source"],
            article["published"], article["category"], article["keywords_matched"],
            article["sentiment"], article["polarity"], article["subjectivity"],
            article["scraped_at"],
        ))
        conn.commit()
        return cur.rowcount > 0
    except Exception as e:
        print(f"[-] DB error: {e}")
        return False


def print_article(article):
    print(f"[{article['category']}] {article['title']}")
    print(f"    Source : {article['source']}")
    print(f"    Keywords: {article['keywords_matched']}")
    print(f"    Sentiment: {article['sentiment']} (pol={article['polarity']}, subj={article['subjectivity']})")
    print(f"    Link   : {article['link']}")
    print(f"    Date   : {article['published']}")
    print("-" * 80)


class TimeoutError(Exception):
    pass


def _timeout_handler(signum, frame):
    raise TimeoutError("Twitter scrape timeout")


def main():
    parser = argparse.ArgumentParser(description="OSINT PH Monitor")
    parser.add_argument("--twitter", action="store_true",
                        help="Enable X/Twitter scraping (may be blocked by Twitter)")
    args = parser.parse_args()

    conn = sqlite3.connect(DB_PATH)
    init_db(conn)

    total_new = 0

    # --- RSS News Feeds ---
    for feed_url in PH_NEWS_FEEDS:
        source = feed_url.split("//")[1].split("/")[0]
        entries = fetch_feed(feed_url)
        for entry in entries:
            article = process_entry(entry, source)
            if article:
                if save_article(conn, article):
                    print_article(article)
                    total_new += 1

    # --- X / Twitter (optional, requires --twitter flag) ---
    if args.twitter:
        signal.signal(signal.SIGALRM, _timeout_handler)
        for query in TWITTER_QUERIES:
            signal.alarm(15)  # 15-second timeout per query
            try:
                tweets = scrape_twitter(query)
            except TimeoutError:
                print(f"[-] Twitter timeout for '{query}', skipping")
                tweets = []
            finally:
                signal.alarm(0)
            for tweet in tweets:
                article = process_entry(tweet, "twitter.com")
                if article:
                    if save_article(conn, article):
                        print_article(article)
                        total_new += 1
    else:
        print("[i] Twitter scraping disabled. Run with --twitter to enable (may be blocked by Twitter).")

    print(f"\n[+] Scan complete. {total_new} new relevant item(s) saved to {DB_PATH}")
    conn.close()


if __name__ == "__main__":
    main()