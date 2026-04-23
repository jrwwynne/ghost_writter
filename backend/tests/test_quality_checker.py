"""Unit tests for the automated quality checker."""

from __future__ import annotations

from backend.models.artifacts import ValidationReport
from backend.services.quality_checker import run_quality_checks


def _empty_report() -> ValidationReport:
    return ValidationReport(
        overall_pass=True,
        claim_validations=[],
        quality_flags=[],
        supported_count=0,
        weakly_supported_count=0,
        unsupported_count=0,
        outdated_count=0,
    )


class TestQualityChecker:
    def test_missing_h1_flagged(self):
        content = "## Introduction\n\nSome text here about AWS.\n\n## Conclusion\n\nDone."
        flags = run_quality_checks(content, _empty_report(), min_word_count=5)
        flag_types = [f.flag_type for f in flags]
        assert "missing_h1" in flag_types

    def test_h1_present_no_flag(self):
        content = (
            "# AWS Lambda Deep Dive\n\n## Introduction\n\nSome content.\n\n"
            "## Conclusion\n\nFinal thoughts here."
        )
        flags = run_quality_checks(content, _empty_report(), min_word_count=5)
        flag_types = [f.flag_type for f in flags]
        assert "missing_h1" not in flag_types

    def test_below_word_count_flagged(self):
        content = "# Title\n\nShort content.\n\n## Conclusion\n\nDone."
        flags = run_quality_checks(content, _empty_report(), min_word_count=800)
        flag_types = [f.flag_type for f in flags]
        assert "below_word_count" in flag_types

    def test_placeholder_text_flagged(self):
        content = (
            "# My Article\n\nlorem ipsum dolor sit amet.\n\n## Conclusion\n\nSummary here."
        )
        flags = run_quality_checks(content, _empty_report(), min_word_count=5)
        flag_types = [f.flag_type for f in flags]
        assert "placeholder_text" in flag_types

    def test_missing_conclusion_flagged(self):
        content = (
            "# AWS Step Functions\n\n## Introduction\n\nContent here.\n\n## Details\n\nMore content."
        )
        flags = run_quality_checks(
            content, _empty_report(), min_word_count=5, require_conclusion=True
        )
        flag_types = [f.flag_type for f in flags]
        assert "missing_conclusion" in flag_types

    def test_conclusion_present_no_flag(self):
        content = (
            "# AWS Step Functions\n\n## Introduction\n\nContent here.\n\n"
            "## Conclusion\n\nSummary of what we covered."
        )
        flags = run_quality_checks(
            content, _empty_report(), min_word_count=5, require_conclusion=True
        )
        flag_types = [f.flag_type for f in flags]
        assert "missing_conclusion" not in flag_types

    def test_unsupported_superlative_flagged(self):
        content = (
            "# AWS Guide\n\nAWS is the best cloud provider.\n\n## Conclusion\n\nDone."
        )
        flags = run_quality_checks(content, _empty_report(), min_word_count=5)
        flag_types = [f.flag_type for f in flags]
        assert "unsupported_superlative" in flag_types

    def test_american_spelling_flagged(self):
        content = (
            "# AWS Guide\n\nWe should optimize our workloads.\n\n## Conclusion\n\nDone."
        )
        flags = run_quality_checks(content, _empty_report(), min_word_count=5)
        flag_types = [f.flag_type for f in flags]
        assert "american_spelling" in flag_types

    def test_clean_content_no_flags(self):
        content = (
            "# Building Serverless Pipelines on AWS\n\n"
            "Modern cloud architectures increasingly rely on serverless services.\n"
            "AWS Lambda, Step Functions, and Amazon Bedrock enable powerful event-driven designs.\n\n"
            "## Architecture Overview\n\n"
            "The pipeline uses Step Functions to orchestrate specialised agents.\n\n"
            "## Conclusion\n\n"
            "We have explored how to build a production-ready serverless pipeline on AWS. "
            "By combining Lambda, Step Functions, and Bedrock, teams can automate complex "
            "workflows without managing infrastructure."
        )
        flags = run_quality_checks(content, _empty_report(), min_word_count=50)
        error_flags = [f for f in flags if f.severity == "error"]
        assert len(error_flags) == 0
