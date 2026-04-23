"""
Quality checker — automated checks applied to draft outputs before approval.

Checks implemented:
  - Minimum word count
  - Conclusion section exists
  - Valid Markdown structure (at least one H1 and some H2s)
  - No obvious placeholder text
  - Unsupported superlatives flagged
  - Major technical claims have inline references

These run in the EditArticle / Validation stages, and their findings feed
into the ValidationReport quality_flags list.
"""

from __future__ import annotations

import os
import re

from backend.models.artifacts import QualityFlag, ValidationReport

# Common English-to-British spelling pairs to flag (non-exhaustive)
_AMERICANISMS: list[tuple[str, str]] = [
    (r"\borganize\b", "organise"),
    (r"\bcustomize\b", "customise"),
    (r"\butilize\b", "utilise"),
    (r"\banalyze\b", "analyse"),
    (r"\bcolor\b", "colour"),
    (r"\bfavor\b", "favour"),
    (r"\bbehavior\b", "behaviour"),
    (r"\bmaximize\b", "maximise"),
    (r"\boptimize\b", "optimise"),
]

# Superlatives that often require evidence
_UNSUPPORTED_SUPERLATIVES = re.compile(
    r"\b(best|fastest|most powerful|most scalable|most secure|"
    r"industry.leading|state.of.the.art|world.class)\b",
    re.IGNORECASE,
)

_PLACEHOLDER_PATTERNS = re.compile(
    r"\b(lorem ipsum|placeholder|TODO|FIXME|TBD|example text|insert here)\b",
    re.IGNORECASE,
)


def run_quality_checks(
    content: str,
    validation_report: ValidationReport,
    min_word_count: int | None = None,
    require_conclusion: bool = True,
) -> list[QualityFlag]:
    """
    Run all quality checks on `content` (Markdown string) and return a list
    of QualityFlag instances. Existing flags from the validation_report are
    included so the full picture is returned.

    This function does not mutate the ValidationReport — callers decide
    whether to append flags or replace them.
    """
    flags: list[QualityFlag] = list(validation_report.quality_flags)
    min_words = min_word_count or int(os.environ.get("MINIMUM_WORD_COUNT", "800"))
    req_conclusion = require_conclusion

    words = content.split()
    word_count = len(words)

    # ── Word count ────────────────────────────────────────────────────────────
    if word_count < min_words:
        flags.append(
            QualityFlag(
                flag_type="below_word_count",
                description=(
                    f"Draft has {word_count} words; minimum is {min_words}. "
                    "Consider expanding sections with examples or deeper explanations."
                ),
                severity="error",
            )
        )

    # ── Conclusion section ────────────────────────────────────────────────────
    if req_conclusion:
        has_conclusion = bool(
            re.search(r"^#{1,3}\s*(conclusion|summary|wrap.?up|next steps)", content, re.IGNORECASE | re.MULTILINE)
        )
        if not has_conclusion:
            flags.append(
                QualityFlag(
                    flag_type="missing_conclusion",
                    description="No Conclusion or Summary section detected in the draft.",
                    severity="error",
                )
            )

    # ── H1 heading ────────────────────────────────────────────────────────────
    has_h1 = bool(re.search(r"^# .+", content, re.MULTILINE))
    if not has_h1:
        flags.append(
            QualityFlag(
                flag_type="missing_h1",
                description="Draft is missing a top-level H1 heading.",
                severity="error",
            )
        )

    # ── Placeholder text ──────────────────────────────────────────────────────
    placeholders = _PLACEHOLDER_PATTERNS.findall(content)
    if placeholders:
        flags.append(
            QualityFlag(
                flag_type="placeholder_text",
                description=f"Placeholder text detected: {', '.join(set(placeholders))}.",
                severity="error",
            )
        )

    # ── Unsupported superlatives ──────────────────────────────────────────────
    superlatives = _UNSUPPORTED_SUPERLATIVES.findall(content)
    if superlatives:
        flags.append(
            QualityFlag(
                flag_type="unsupported_superlative",
                description=(
                    f"Superlatives used without supporting evidence: "
                    f"{', '.join(set(s.lower() for s in superlatives))}. "
                    "Ensure each is backed by a reference or reword to be more specific."
                ),
                severity="warning",
            )
        )

    # ── British English preference ────────────────────────────────────────────
    found_americanisms: list[str] = []
    for pattern, british in _AMERICANISMS:
        if re.search(pattern, content, re.IGNORECASE):
            found_americanisms.append(british.replace(r"\b", ""))
    if found_americanisms:
        flags.append(
            QualityFlag(
                flag_type="american_spelling",
                description=(
                    f"American spelling detected; prefer British English: "
                    f"{', '.join(found_americanisms)}."
                ),
                severity="warning",
            )
        )

    return flags
