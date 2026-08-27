"""
Nexus ERP - Support Knowledge Base & Article Recommendation Engine
Matches customer support ticket inquiries with relevant standard solution articles
using lexical search and TF-IDF relevance scoring.
"""

from typing import NamedTuple

class KBArticle(NamedTuple):
    article_id: str
    title: str
    category: str
    content: str
    keywords: list[str]

class KnowledgeBaseEngine:
    """
    Automated customer self-service knowledge base search engine.
    """

    SAMPLE_ARTICLES = [
        KBArticle("KB-001", "How to Configure 100G Optical Transceivers", "Hardware", "Ensure LC connector is clean and QSFP28 port is unlocked before insertion.", ["optics", "transceiver", "sfp", "port", "switch"]),
        KBArticle("KB-002", "Resolving Redundant Power Supply Faults", "Hardware", "Amber blinking LED indicates PSU voltage fluctuation. Verify AC input voltage.", ["psu", "power", "supply", "amber", "voltage"]),
        KBArticle("KB-003", "Understanding Accounts Receivable Aging Buckets", "Billing", "Invoices past 30 days are flagged as overdue. Contact accounting for payment reconciliation.", ["invoice", "ar", "aging", "overdue", "payment"]),
        KBArticle("KB-004", "Annual PTO Leave Accrual Policy", "HR", "Employees accrue 1.67 vacation days per month worked up to 20 annual days.", ["pto", "leave", "vacation", "accrual", "hr"]),
    ]

    @classmethod
    def recommend_articles(cls, query_text: str, top_n: int = 3) -> list[dict]:
        """
        Scores KB articles based on keyword overlap with ticket query string.
        """
        words = set(query_text.lower().split())
        scored = []

        for art in cls.SAMPLE_ARTICLES:
            score = 0
            for kw in art.keywords:
                if kw in words or any(kw in w for w in words):
                    score += 10

            title_words = set(art.title.lower().split())
            score += len(words.intersection(title_words)) * 15

            if score > 0:
                scored.append({
                    'article_id': art.article_id,
                    'title': art.title,
                    'category': art.category,
                    'relevance_score': score,
                    'snippet': art.content[:100] + "..."
                })

        scored.sort(key=lambda x: x['relevance_score'], reverse=True)
        return scored[:top_n]
