"""
Agent 1: Content Analyst
========================
Classifies articles into OSAEC, NVE_SHOOTING, or OTHER categories.
Extracts keywords, sentiment, confidence scores, and named entities.
"""

import re
from datetime import datetime
from typing import Dict, List, Optional

# Try to import textblob for sentiment; fallback to simple heuristic
try:
    from textblob import TextBlob
    HAS_TEXTBLOB = True
except ImportError:
    HAS_TEXTBLOB = False

# OSAEC-related keywords (English + Tagalog)
OSAEC_KEYWORDS = [
    # English
    "child sexual abuse", "child exploitation", "online sexual abuse",
    "child pornography", "CSAM", "child sexual abuse material",
    "online child exploitation", "OSEC", "OSAEC", "child grooming",
    "sexual abuse of children", "child trafficking", "cybersex trafficking",
    "live-stream sexual abuse", "webcam child abuse",
    # Tagalog / Bisaya
    "pang-aabuso sa bata", "eksplutasyon ng bata", "biyolohikal na abuso",
    "online na pang-aabuso", "pornograpiyang bata", "pag-aabuso sa bata sa online",
    "pang-aabuso sa bata sa webcam", "pag-aabuso sa bata sa internet",
    "pag-aabuso sa bata sa cellphone", "pag-aabuso sa bata sa social media",
]

# NVE / Shooting-related keywords (English + Tagalog)
NVE_KEYWORDS = [
    # English
    "shooting", "mass shooting", "school shooting", "gun violence",
    "active shooter", "firearm", "shooting incident", "gunman",
    "armed attack", "violent extremism", "terrorist attack",
    "bombing", "explosion", "assault rifle", "handgun",
    # Tagalog / Bisaya
    "pabaril", "pagbabaril", "tira-tira", "pagputok ng bomba",
    "pagputok", "pag-atake ng may baril", "pambihirang karahasan",
    "ekstrimabiyentong karahasan", "pagputok ng bomba",
]


class ContentAnalystAgent:
    """Analyzes news articles for OSAEC / NVE / OTHER classification."""

    def __init__(self):
        self.name = "Content Analyst Agent"
        self.version = "1.0.0"

    def analyze(self, title: str, content: str = "") -> Dict:
        """
        Analyze an article and return classification results.
        """
        text = f"{title} {content}".lower()
        combined = f"{title} {content}"

        osaec_score = self._score_keywords(text, OSAEC_KEYWORDS)
        nve_score = self._score_keywords(text, NVE_KEYWORDS)

        # Determine category
        if osaec_score > 0 and nve_score > 0:
            category = "OSAEC_NVE" if osaec_score >= nve_score else "NVE_OSAEC"
        elif osaec_score > 0:
            category = "OSAEC"
        elif nve_score > 0:
            category = "NVE_SHOOTING"
        else:
            category = "OTHER"

        confidence = min(95, max(osaec_score, nve_score) * 20 + 50)
        sentiment = self._get_sentiment(combined)
        keywords = self._extract_matched_keywords(text)
        entities = self._extract_entities(combined)

        return {
            "agent": self.name,
            "version": self.version,
            "category": category,
            "confidence": round(confidence, 1),
            "sentiment": sentiment,
            "osaec_score": osaec_score,
            "nve_score": nve_score,
            "keywords_matched": keywords,
            "entities": entities,
            "analyzed_at": datetime.utcnow().isoformat() + "Z",
        }

    def _score_keywords(self, text: str, keywords: List[str]) -> int:
        score = 0
        for kw in keywords:
            if kw.lower() in text:
                score += 1
        return score

    def _get_sentiment(self, text: str) -> str:
        if not text.strip():
            return "neutral"
        if HAS_TEXTBLOB:
            polarity = TextBlob(text).sentiment.polarity
            if polarity > 0.1:
                return "positive"
            elif polarity < -0.1:
                return "negative"
            return "neutral"
        # Fallback heuristic
        negative_words = ["kill", "death", "abuse", "exploit", "shoot", "attack", "bomb", "violence"]
        positive_words = ["rescue", "save", "arrest", "protect", "help", "victory", "justice"]
        text_lower = text.lower()
        neg_count = sum(1 for w in negative_words if w in text_lower)
        pos_count = sum(1 for w in positive_words if w in text_lower)
        if neg_count > pos_count:
            return "negative"
        elif pos_count > neg_count:
            return "positive"
        return "neutral"

    def _extract_matched_keywords(self, text: str) -> List[str]:
        matched = []
        all_keywords = OSAEC_KEYWORDS + NVE_KEYWORDS
        for kw in all_keywords:
            if kw.lower() in text:
                matched.append(kw)
        return matched

    def _extract_entities(self, text: str) -> Dict[str, List[str]]:
        """Simple entity extraction using regex patterns."""
        entities = {
            "locations": [],
            "organizations": [],
            "persons": [],
        }
        # Philippine locations (simple pattern match)
        ph_locations = [
            "manila", "quezon city", "cebu", "davao", "makati", "pasig",
            "taguig", "iloilo", "zamboanga", "cagayan de oro", "bacolod",
            "pampanga", "bulacan", "laguna", "cavite", "rizal", "batangas",
        ]
        text_lower = text.lower()
        for loc in ph_locations:
            if loc in text_lower:
                entities["locations"].append(loc.title())
        return entities


# Convenience function for quick import
def analyze_article(title: str, content: str = "") -> Dict:
    agent = ContentAnalystAgent()
    return agent.analyze(title, content)