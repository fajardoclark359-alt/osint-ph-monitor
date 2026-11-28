#!/usr/bin/env python3
"""
OSINT PH Monitor - Flask Web Dashboard
Serves a clean, modern UI for viewing OSAEC and NVE/Shooting incident monitoring results.
Authorized security research use only.
"""

import sqlite3
import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, jsonify, abort

# Import AI agents
from agents.content_analyst import ContentAnalystAgent
from agents.trend_alert_agent import TrendAlertAgent

app = Flask(__name__)

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "osint_ph_monitor.db")

CATEGORY_LABELS = {
    "OSAEC": "OSAEC / Online Child Sexual Abuse",
    "NVE_SHOOTING": "NVE / Shooting / Violent Extremism",
    "OTHER": "Other / Unclassified",
}

SENTIMENT_LABELS = {
    "Positive": "Positibo",
    "Negative": "Negatibo",
    "Neutral": "Neutral",
}

# Initialize AI agents
content_analyst = ContentAnalystAgent()
trend_agent = TrendAlertAgent()


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.route("/")
def index():
    conn = get_db()
    cur = conn.cursor()

    # Filter params
    category = request.args.get("category", "all")
    sentiment = request.args.get("sentiment", "all")
    search = request.args.get("search", "").strip()

    query = "SELECT * FROM articles WHERE 1=1"
    params = []

    if category != "all":
        query += " AND category = ?"
        params.append(category)

    if sentiment != "all":
        query += " AND sentiment = ?"
        params.append(sentiment)

    if search:
        query += " AND (title LIKE ? OR keywords_matched LIKE ? OR source LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%", f"%{search}%"])

    query += " ORDER BY scraped_at DESC"

    cur.execute(query, params)
    articles = cur.fetchall()

    # Summary stats
    cur.execute("SELECT COUNT(*) as total FROM articles")
    total = cur.fetchone()["total"]

    cur.execute("SELECT COUNT(*) as osaec FROM articles WHERE category = 'OSAEC'")
    osaec_count = cur.fetchone()["osaec"]

    cur.execute("SELECT COUNT(*) as nve FROM articles WHERE category = 'NVE_SHOOTING'")
    nve_count = cur.fetchone()["nve"]

    cur.execute("SELECT COUNT(*) as today FROM articles WHERE date(scraped_at) = date('now')")
    today_count = cur.fetchone()["today"]

    cur.execute("SELECT category, COUNT(*) as cnt FROM articles GROUP BY category")
    category_stats = [dict(row) for row in cur.fetchall()]

    cur.execute("SELECT sentiment, COUNT(*) as cnt FROM articles GROUP BY sentiment")
    sentiment_stats = [dict(row) for row in cur.fetchall()]

    cur.execute("SELECT source, COUNT(*) as cnt FROM articles GROUP BY source ORDER BY cnt DESC LIMIT 10")
    source_stats = [dict(row) for row in cur.fetchall()]

    conn.close()

    stats = {
        "total": total,
        "osaec": osaec_count,
        "nve": nve_count,
        "today": today_count,
        "category_stats": category_stats,
        "sentiment_stats": sentiment_stats,
        "source_stats": source_stats,
    }

    return render_template(
        "index.html",
        articles=articles,
        stats=stats,
        category=category,
        sentiment=sentiment,
        search=search,
        category_labels=CATEGORY_LABELS,
        sentiment_labels=SENTIMENT_LABELS,
    )


@app.route("/article/<int:article_id>")
def article_detail(article_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM articles WHERE id = ?", (article_id,))
    article = cur.fetchone()
    conn.close()

    if article is None:
        abort(404)

    return render_template(
        "detail.html",
        article=article,
        category_labels=CATEGORY_LABELS,
        sentiment_labels=SENTIMENT_LABELS,
    )


@app.route("/api/articles")
def api_articles():
    """JSON API endpoint for external consumption."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM articles ORDER BY scraped_at DESC LIMIT 100")
    rows = cur.fetchall()
    conn.close()

    articles = [dict(row) for row in rows]
    return jsonify({"count": len(articles), "results": articles})


@app.route("/api/agent/analyze", methods=["POST"])
def api_agent_analyze():
    """Agent 1: Analyze a single article with Content Analyst Agent."""
    data = request.get_json(silent=True) or {}
    title = data.get("title", "")
    content = data.get("content", "")

    result = content_analyst.analyze(title, content)
    return jsonify(result)


@app.route("/api/agent/trends")
def api_agent_trends():
    """Agent 2: Get trend analysis from Trend & Alert Agent."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM articles ORDER BY scraped_at DESC")
    rows = cur.fetchall()
    conn.close()

    articles = [dict(row) for row in rows]
    trends = trend_agent.analyze_trends(articles)
    return jsonify(trends)


@app.route("/api/agent/alerts")
def api_agent_alerts():
    """Agent 2: Get active alerts."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM articles ORDER BY scraped_at DESC")
    rows = cur.fetchall()
    conn.close()

    articles = [dict(row) for row in rows]
    trends = trend_agent.analyze_trends(articles)
    return jsonify({"alerts": trends.get("alerts", []), "spike_detected": trends.get("spike_detected", False)})


@app.route("/api/agent/report")
def api_agent_report():
    """Agent 2: Generate daily/weekly report."""
    period = request.args.get("period", "daily")

    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM articles ORDER BY scraped_at DESC")
    rows = cur.fetchall()
    conn.close()

    articles = [dict(row) for row in rows]
    report = trend_agent.generate_report(articles, period=period)
    return jsonify(report)


@app.route("/health")
def health():
    return jsonify({"status": "ok", "service": "osint-ph-monitor", "agents": ["content_analyst", "trend_alert_agent"]})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)