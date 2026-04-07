"""Tests for email generation and quality gate."""
import pytest

import services.email_generator as email_generator
from services.email_generator import passes_quality_gate, generate_email


class TestQualityGate:
    """Test email quality gate."""
    
    def test_missing_subject_fails(self):
        """Test that missing SUBJECT: fails."""
        email = "This is just a body without subject marker"
        passed, reason = passes_quality_gate(email)
        assert passed is False
        assert "subject" in reason
    
    def test_missing_body_fails(self):
        """Test that missing BODY: fails."""
        email = "SUBJECT: Test Subject\n\nThis is content"
        passed, reason = passes_quality_gate(email)
        assert passed is False
        assert "body" in reason
    
    def test_too_short_fails(self):
        """Test that too short email fails."""
        email = "SUBJECT: Test\n\nBODY:\nHi."
        passed, reason = passes_quality_gate(email)
        assert passed is False
        assert "short" in reason
    
    def test_spam_words_fails(self):
        """Test that spam words cause failure."""
        email = "SUBJECT: Free money!\n\nBODY:\n" + "word " * 60 + " guaranteed"
        passed, reason = passes_quality_gate(email)
        assert passed is False
        assert "spam" in reason
    
    def test_valid_email_passes(self):
        """Test that valid email passes."""
        email = """SUBJECT: Follow-up on our conversation

BODY:
Hi John,

I wanted to follow up on our discussion about workflow automation and the bottlenecks your team mentioned around releases, approvals, and manual reporting.

Teams in your position usually tell us they want better visibility, fewer repetitive handoffs, and a simpler process for keeping leadership updated without creating more admin work.

Our platform helps streamline those workflows, reduce manual coordination, and give managers a clearer view of progress without forcing the team to adopt a heavy process.

Would you have 15 minutes this week to see whether this could fit your current setup and priorities?

Best,
Sales Team"""
        passed, reason = passes_quality_gate(email)
        assert passed is True


class TestEmailGeneration:
    """Test email generation service."""
    
    async def test_fallback_used_on_failure(self, monkeypatch):
        """Test fallback template on generation failure."""
        lead = {
            "id": "lead_123",
            "name": "Test User",
            "industry": "saas",
            "company_name": "TestCorp",
            "role": "CTO",
            "segment": "enterprise",
            "product_id": "prod_123",
        }
        
        product = {
            "id": "prod_123",
            "name": "Test Platform",
            "category": "saas",
            "description": "Test platform",
        }
        
        async def raise_generation_error(*args, **kwargs):
            raise RuntimeError("forced failure")

        monkeypatch.setattr(email_generator, "generate_email_with_retry", raise_generation_error)

        result = await generate_email(lead, product)
        assert "email" in result
        assert result["model"] == "fallback"
