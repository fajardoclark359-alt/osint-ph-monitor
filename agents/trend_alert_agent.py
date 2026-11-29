"""
Agent 2: Trend & Alert Agent
============================
Detects trends in article volume, category spikes, sentiment shifts,
and generates alerts when thresholds are exceeded.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional
from collections import Counter, defaultdict


class TrendAlertAgent:
    """Monitors article trends and generates alerts."""

    def __init__(self):
        self.name = "Trend & Alert Agent"
        self.version = "1.0.0"
        self.osaec_threshold = 3
        self.nve_threshold = 3
        self.spike_threshold = 5

    def analyze_trends(self, articles: List[Dict]) -> Dict:
        """
        Analyze trends from a list of article dicts.
        Each article should have: category, sentiment, published_at, source, keywords_matched
        """
        now = datetime.utcnow()
        last_24h = now - timedelta(hours=24)
        last_7d = now - timedelta(days=7)

        total = len(articles)
        recent_24h = []
        recent_7d = []

        category_counts = Counter()
        sentiment_counts = Counter()
        source_counts = Counter()
        keyword_counts = Counter()

        osaec_recent = 0
        nve_recent = 0

        for art in articles:
            try:
                pub_str = art.get("published", "") or art.get("published_at", "")
                if pub_str:
                    pub_date = datetime.fromisoformat(pub_str.replace("Z", "+00:00")).replace(tzinfo=None)
                else:
                    pub_date = now
            except Exception:
                pub_date = now

            if pub_date >= last_24h:
                recent_24h.append(art)
            if pub_date >= last_7d:
                recent_7d.append(art)

            cat = art.get("category", "OTHER")
            category_counts[cat] += 1
            if cat == "OSAEC":
                osaec_recent += 1
            elif cat == "NVE_SHOOTING":
                nve_recent += 1

            sentiment_counts[art.get("sentiment", "neutral")] += 1
            source_counts[art.get("source", "unknown")] += 1
            kw_raw = art.get("keywords_matched", "")
            for kw in [k.strip() for k in str(kw_raw).split(",") if k.strip()]:
                keyword_counts[kw] += 1

        # Spike detection
        spike_detected = False
        spike_details = []
        if osaec_recent >= self.osaec_threshold:
            spike_detected = True
            spike_details.append(f"OSAEC articles in last 24h: {osaec_recent} (threshold: {self.osaec_threshold})")
        if nve_recent >= self.nve_threshold:
            spike_detected = True
            spike_details.append(f"NVE/Shooting articles in last 24h: {nve_recent} (threshold: {self.nve_threshold})")
        if len(recent_24h) >= self.spike_threshold:
            spike_detected = True
            spike_details.append(f"Total articles in last 24h: {len(recent_24h)} (threshold: {self.spike_threshold})")

        # Generate alerts
        alerts = []
        if osaec_recent >= self.osaec_threshold:
            alerts.append({
                "level": "critical",
                "type": "osaec_spike",
                "message": f"OSAEC article spike detected: {osaec_recent} articles in last 24 hours",
                "count": osaec_recent,
                "threshold": self.osaec_threshold,
                "generated_at": now.isoformat() + "Z",
            })
        if nve_recent >= self.nve_threshold:
            alerts.append({
                "level": "high",
                "type": "nve_spike",
                "message": f"NVE/Shooting article spike detected: {nve_recent} articles in last 24 hours",
                "count": nve_recent,
                "threshold": self.nve_threshold,
                "generated_at": now.isoformat() + "Z",
            })

        return {
            "agent": self.name,
            "version": self.version,
            "total_articles": total,
            "articles_24h": len(recent_24h),
            "articles_7d": len(recent_7d),
            "category_distribution": dict(category_counts),
            "sentiment_distribution": dict(sentiment_counts),
            "source_distribution": dict(source_counts),
            "top_keywords": dict(keyword_counts.most_common(10)),
            "osaec_count_24h": osaec_recent,
            "nve_count_24h": nve_recent,
            "spike_detected": spike_detected,
            "spike_details": spike_details,
            "alerts": alerts,
            "analyzed_at": now.isoformat() + "Z",
        }

    def generate_report(self, articles: List[Dict], period: str = "daily") -> Dict:
        """Generate a daily or weekly summary report."""
        trends = self.analyze_trends(articles)
        now = datetime.utcnow()

        if period == "daily":
            period_label = "Last 24 Hours"
        elif period == "weekly":
            period_label = "Last 7 Days"
        else:
            period_label = "Custom Period"

        report = {
            "report_type": period,
            "period_label": period_label,
            "generated_at": now.isoformat() + "Z",
            "summary": trends,
            "recommendations": [],
        }

        if trends["osaec_count_24h"] > 0:
            report["recommendations"].append(
                "Review OSAEC-flagged articles immediately and coordinate with law enforcement."
            )
        if trends["nve_count_24h"] > 0:
            report["recommendations"].append(
                "Monitor NVE/Shooting incidents for public safety threats."
            )
        if not trends["alerts"]:
            report["recommendations"].append("No critical alerts. Continue routine monitoring.")

        return report


# Convenience function
def analyze_trends(articles: List[Dict]) -> Dict:
    agent = TrendAlertAgent()
    return agent.analyze_trends(articles)


def generate_report(articles: List[Dict], period: str = "daily") -> Dict:
    agent = TrendAlertAgent()
    return agent.generate_report(articles, period)