"""
PRD Content Quality Analyzer
Checks for vague language, missing metrics, incomplete user stories, and other quality issues.
"""

import re
from dataclasses import dataclass


@dataclass
class QualityIssue:
    """A content quality issue found in the document."""
    line: int
    column: int
    end_column: int | None
    severity: str  # "error" | "warning" | "info" | "hint"
    message: str
    code: str
    source: str
    suggestion: str | None = None


# Patterns that indicate vague language
VAGUE_PATTERNS: list[tuple[re.Pattern, str, str]] = [
    (
        re.compile(r"\bimprove\b", re.IGNORECASE),
        '"improve" is vague - specify what improves and by how much',
        "Replace with specific measurable improvement (e.g., 'reduce load time by 40%')",
    ),
    (
        re.compile(r"\bbetter\b", re.IGNORECASE),
        '"better" is vague - define measurable criteria for improvement',
        "Specify what 'better' means with a metric (e.g., 'increase accuracy from 85% to 95%')",
    ),
    (
        re.compile(r"\bfaster\b", re.IGNORECASE),
        '"faster" is vague - include specific performance targets',
        "Add a specific target (e.g., 'reduce response time from 2s to 200ms')",
    ),
    (
        re.compile(r"\beasier\b", re.IGNORECASE),
        '"easier" is vague - describe the specific UX improvement',
        "Define what 'easier' means (e.g., 'reduce steps from 5 to 2')",
    ),
    (
        re.compile(r"\bmore efficient\b", re.IGNORECASE),
        '"more efficient" is vague - quantify the efficiency gain',
        "Specify the efficiency metric (e.g., 'reduce processing time by 60%')",
    ),
    (
        re.compile(r"\bsignificant(?:ly)?\b", re.IGNORECASE),
        '"significantly" is vague - provide a number or threshold',
        "Replace with a specific quantity or percentage",
    ),
    (
        re.compile(r"\bvarious\b", re.IGNORECASE),
        '"various" is vague - list the specific items',
        "Enumerate all items instead of using 'various'",
    ),
    (
        re.compile(r"\betc\.?\b", re.IGNORECASE),
        '"etc." leaves requirements ambiguous - list all items explicitly',
        "Replace with the complete list of items",
    ),
    (
        re.compile(r"\band so on\b", re.IGNORECASE),
        '"and so on" is incomplete - enumerate all items',
        "List all items explicitly",
    ),
    (
        re.compile(r"\bsomehow\b", re.IGNORECASE),
        '"somehow" indicates an undefined mechanism',
        "Describe the specific mechanism or approach",
    ),
    (
        re.compile(r"\bmaybe\b", re.IGNORECASE),
        '"maybe" indicates uncertainty - make a decision or flag as open question',
        "Either commit to the requirement or add to Open Questions section",
    ),
    (
        re.compile(r"\bprobably\b", re.IGNORECASE),
        '"probably" indicates uncertainty - verify and commit',
        "Research and state definitively, or add to Open Questions",
    ),
    (
        re.compile(r"\bmight\b", re.IGNORECASE),
        '"might" is noncommittal - specify if this IS a requirement or not',
        "Use 'will' for requirements, 'will not' for non-goals, or move to Open Questions",
    ),
    (
        re.compile(r"\ba lot\b", re.IGNORECASE),
        '"a lot" is unquantified - provide specific numbers',
        "Replace with actual quantities or measurements",
    ),
    (
        re.compile(r"\bshould be\s+(good|great|nice|fine)\b", re.IGNORECASE),
        "Subjective quality descriptor without measurable criteria",
        "Define specific acceptance criteria instead of subjective terms",
    ),
]

# Patterns for detecting user stories
USER_STORY_FULL = re.compile(
    r"as\s+an?\s+(.+?),\s*i\s+want\s+(.+?),?\s*so\s+that\s+(.+)",
    re.IGNORECASE,
)
USER_STORY_PARTIAL_ROLE = re.compile(r"as\s+an?\s+", re.IGNORECASE)
USER_STORY_MISSING_BENEFIT = re.compile(
    r"as\s+an?\s+(.+?),\s*i\s+want\s+(.+?)(?:\.|$)", re.IGNORECASE
)

# Patterns for metrics
METRIC_PATTERNS = [
    re.compile(r"\d+%"),  # percentages
    re.compile(r"\d+\s*(ms|seconds?|minutes?|hours?|days?)"),  # time
    re.compile(r"\$\d+"),  # currency
    re.compile(r"\d+x"),  # multipliers
    re.compile(r"\d+\s*(users?|customers?|requests?)"),  # counts
]


def analyze_quality(text: str) -> list[QualityIssue]:
    """
    Analyze content quality of a PRD document.
    Returns a list of quality issues found.
    """
    lines = text.split("\n")
    issues: list[QualityIssue] = []

    in_code_block = False

    for i, line in enumerate(lines):
        stripped = line.strip()

        # Skip code blocks
        if stripped.startswith("```"):
            in_code_block = not in_code_block
            continue
        if in_code_block:
            continue

        # Skip headings (they're checked by structure analyzer)
        if stripped.startswith("#"):
            continue

        # Skip empty lines
        if not stripped:
            continue

        # Check for vague language
        issues.extend(_check_vague_language(i, line))

        # Check for incomplete user stories
        issues.extend(_check_user_stories(i, line))

        # Check for TODO/TBD markers
        issues.extend(_check_placeholders(i, line))

        # Check for missing acceptance criteria near user stories
        issues.extend(_check_acceptance_criteria(i, line, lines))

    # Document-level checks
    issues.extend(_check_document_level(text, lines))

    return issues


def _check_vague_language(line_num: int, line: str) -> list[QualityIssue]:
    """Check a line for vague language patterns."""
    issues = []
    for pattern, message, suggestion in VAGUE_PATTERNS:
        for match in pattern.finditer(line):
            issues.append(
                QualityIssue(
                    line=line_num,
                    column=match.start(),
                    end_column=match.end(),
                    severity="warning",
                    message=f"Vague language: {message}",
                    code="prd-vague-language",
                    source="quality",
                    suggestion=suggestion,
                )
            )
    return issues


def _check_user_stories(line_num: int, line: str) -> list[QualityIssue]:
    """Check for incomplete user stories."""
    issues = []

    # Only check lines that look like they're attempting a user story
    if not USER_STORY_PARTIAL_ROLE.search(line):
        return issues

    # Check for complete user story
    if USER_STORY_FULL.search(line):
        return issues  # Complete user story, no issues

    # Check for user story missing "so that" benefit
    if USER_STORY_MISSING_BENEFIT.search(line):
        issues.append(
            QualityIssue(
                line=line_num,
                column=0,
                end_column=len(line),
                severity="warning",
                message='User story missing "so that [benefit]" clause - benefits help prioritize features',
                code="prd-incomplete-user-story",
                source="quality",
                suggestion='Add "so that [benefit]" to explain why this capability matters',
            )
        )
    else:
        issues.append(
            QualityIssue(
                line=line_num,
                column=0,
                end_column=len(line),
                severity="warning",
                message='Incomplete user story - use format: "As a [role], I want [action], so that [benefit]"',
                code="prd-incomplete-user-story",
                source="quality",
                suggestion='Complete the user story with "I want [action], so that [benefit]"',
            )
        )

    return issues


def _check_placeholders(line_num: int, line: str) -> list[QualityIssue]:
    """Check for TODO/TBD/placeholder markers."""
    issues = []
    placeholder_pattern = re.compile(
        r"\b(TODO|TBD|TBC|FIXME|PLACEHOLDER|XXX|FILL\s*IN)\b", re.IGNORECASE
    )

    for match in placeholder_pattern.finditer(line):
        issues.append(
            QualityIssue(
                line=line_num,
                column=match.start(),
                end_column=match.end(),
                severity="info",
                message=f'Unresolved placeholder "{match.group()}" - complete before review',
                code="prd-placeholder",
                source="quality",
                suggestion="Replace with actual content before sharing the PRD",
            )
        )

    # Check for bracket placeholders like [insert here]
    bracket_pattern = re.compile(r"\[(?:insert|add|fill|your|example|placeholder).+?\]", re.IGNORECASE)
    for match in bracket_pattern.finditer(line):
        issues.append(
            QualityIssue(
                line=line_num,
                column=match.start(),
                end_column=match.end(),
                severity="info",
                message=f"Template placeholder found: {match.group()} - needs real content",
                code="prd-template-placeholder",
                source="quality",
                suggestion="Replace this placeholder with actual content",
            )
        )

    return issues


def _check_acceptance_criteria(
    line_num: int, line: str, lines: list[str]
) -> list[QualityIssue]:
    """Check if user stories have associated acceptance criteria."""
    issues = []

    if not USER_STORY_FULL.search(line):
        return issues

    # Look ahead a few lines for acceptance criteria
    has_criteria = False
    for j in range(line_num + 1, min(line_num + 5, len(lines))):
        if re.search(r"acceptance\s+criteria|AC:|given.*when.*then", lines[j], re.IGNORECASE):
            has_criteria = True
            break
        # Stop if we hit another user story or heading
        if USER_STORY_PARTIAL_ROLE.search(lines[j]) or lines[j].strip().startswith("#"):
            break

    if not has_criteria:
        issues.append(
            QualityIssue(
                line=line_num,
                column=0,
                end_column=None,
                severity="hint",
                message="User story lacks acceptance criteria - add testable conditions for completion",
                code="prd-missing-acceptance-criteria",
                source="quality",
                suggestion="Add acceptance criteria below the user story (e.g., 'AC: Given [context], when [action], then [result]')",
            )
        )

    return issues


def _check_document_level(text: str, lines: list[str]) -> list[QualityIssue]:
    """Run document-level quality checks."""
    issues = []

    # Check if the document has any metrics/numbers
    has_metrics = any(
        pattern.search(text) for pattern in METRIC_PATTERNS
    )

    if not has_metrics and len(lines) > 20:
        issues.append(
            QualityIssue(
                line=0,
                column=0,
                end_column=None,
                severity="warning",
                message="PRD contains no quantifiable metrics - add specific numbers, percentages, or targets",
                code="prd-no-metrics",
                source="quality",
                suggestion="Add measurable success criteria with specific targets (e.g., 'reduce latency to <200ms')",
            )
        )

    # Check document length (too short might indicate incompleteness)
    non_empty_lines = [l for l in lines if l.strip()]
    if len(non_empty_lines) < 15:
        issues.append(
            QualityIssue(
                line=0,
                column=0,
                end_column=None,
                severity="info",
                message="PRD appears very short - ensure all key sections are adequately detailed",
                code="prd-too-short",
                source="quality",
                suggestion="A thorough PRD typically has 50+ lines of content across all sections",
            )
        )

    return issues
