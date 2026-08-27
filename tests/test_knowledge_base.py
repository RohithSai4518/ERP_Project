"""
Unit Tests for apps.support.knowledge_base:
Tests Customer Helpdesk KB Article search and Keyword Relevance matching.
"""

from django.test import TestCase
from apps.support.knowledge_base import KnowledgeBaseEngine

class KnowledgeBaseTestCase(TestCase):
    def test_article_search_and_recommendation(self):
        query = "How do I fix an amber blinking light on my server power supply?"
        recs = KnowledgeBaseEngine.recommend_articles(query, top_n=2)
        
        self.assertGreaterEqual(len(recs), 1)
        top_rec = recs[0]
        self.assertEqual(top_rec['article_id'], "KB-002")
        self.assertIn("Power Supply", top_rec['title'])
        self.assertGreater(top_rec['relevance_score'], 0)
