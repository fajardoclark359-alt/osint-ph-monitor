# OSINT PH Monitor - AI Agents

Two AI agents to assist with OSINT monitoring for the Philippines.

## Agent 1: Content Analyst (`content_analyst.py`)

Classifies articles into **OSAEC**, **NVE_SHOOTING**, or **OTHER**.
Extracts keywords, sentiment, confidence scores, and named entities.

**Usage:**
```python
from agents.content_analyst import ContentAnalystAgent, analyze_article

agent = ContentAnalystAgent()
result = agent.analyze("Child abuse case in Manila", "Online sexual abuse of children reported...")
# or
result = analyze_article("Title", "Content")
```

**Returns:**
```json
{
  "agent": "Content Analyst Agent",
  "category": "OSAEC",
  "confidence": 85.0,
  "sentiment": "negative",
  "osaec_score": 2,
  "nve_score": 0,
  "keywords_matched": ["online sexual abuse", "child abuse"],
  "entities": {"locations": ["Manila"], "organizations": [], "persons": []},
  "analyzed_at": "2024-01-01T00:00:00Z"
}
```

## Agent 2: Trend & Alert Agent (`trend_alert_agent.py`)

Detects trends in article volume, category spikes, sentiment shifts,
and generates alerts when thresholds are exceeded.

**Usage:**
```python
from agents.trend_alert_agent import TrendAlertAgent, analyze_trends, generate_report

agent = TrendAlertAgent()
trends = agent.analyze_trends(articles_list)
report = agent.generate_report(articles_list, period="daily")
```

**Alerts:**
- Critical: OSAEC spike (>=3 articles in 24h)
- High: NVE/Shooting spike (>=3 articles in 24h)
- High: Total article spike (>=5 articles in 24h)

## API Endpoints (Flask)

- `POST /api/agent/analyze` — Analyze single article
- `GET /api/agent/trends` — Trend analysis
- `GET /api/agent/alerts` — Active alerts
- `GET /api/agent/report?period=daily` — Generate report