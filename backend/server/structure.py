"""
PRD Structure Analyzer
Detects document sections, headings, and compares against the standard PRD template.
"""

import re
from dataclasses import dataclass, field
from .templates import get_all_section_names, get_required_sections


@dataclass
class Section:
    """A detected section in the document."""
    name: str
    heading: str
    level: int
    start_line: int
    end_line: int = -1
    content: str = ""
    subsections: list["Section"] = field(default_factory=list)


@dataclass
class StructureAnalysis:
    """Result of structural analysis."""
    sections: list[Section]
    missing_required: list[str]
    missing_optional: list[str]
    issues: list[dict]


def parse_sections(text: str) -> list[Section]:
    """
    Parse markdown text into a list of sections based on headings.
    Supports ATX-style headings (# Heading).
    """
    lines = text.split("\n")
    sections: list[Section] = []
    current_section: Section | None = None

    heading_pattern = re.compile(r"^(#{1,6})\s+(.+)$")

    for i, line in enumerate(lines):
        match = heading_pattern.match(line.strip())
        if match:
            # Close the previous section
            if current_section and current_section.end_line == -1:
                current_section.end_line = i - 1
                current_section.content = "\n".join(
                    lines[current_section.start_line + 1 : i]
                ).strip()

            level = len(match.group(1))
            heading_text = match.group(2).strip()

            current_section = Section(
                name=heading_text,
                heading=line.strip(),
                level=level,
                start_line=i,
            )
            sections.append(current_section)

    # Close the last section
    if current_section and current_section.end_line == -1:
        current_section.end_line = len(lines) - 1
        current_section.content = "\n".join(
            lines[current_section.start_line + 1 :]
        ).strip()

    return sections


def find_missing_sections(found_sections: list[Section]) -> tuple[list[str], list[str]]:
    """
    Compare found sections against the standard PRD template.
    Returns (missing_required, missing_optional).
    """
    found_names = [s.name.lower().strip() for s in found_sections]
    all_sections = get_all_section_names()
    required = [s.lower() for s in get_required_sections()]

    missing_required = []
    missing_optional = []

    for section_name in all_sections:
        name_lower = section_name.lower()
        # Check if any found section is a reasonable match
        found = any(
            _fuzzy_section_match(name_lower, found_name)
            for found_name in found_names
        )

        if not found:
            if name_lower in required:
                missing_required.append(section_name)
            else:
                missing_optional.append(section_name)

    return missing_required, missing_optional


def _fuzzy_section_match(template_name: str, found_name: str) -> bool:
    """
    Check if a found section name reasonably matches a template section name.
    Allows for variations like "Goals" matching "Goals & Objectives".
    """
    # Exact match
    if template_name == found_name:
        return True

    # One contains the other
    if template_name in found_name or found_name in template_name:
        return True

    # Check individual words overlap (at least 50% of template words)
    template_words = set(re.findall(r"\w+", template_name))
    found_words = set(re.findall(r"\w+", found_name))

    # Remove common stop words
    stop_words = {"and", "or", "the", "a", "an", "&"}
    template_words -= stop_words
    found_words -= stop_words

    if not template_words:
        return False

    overlap = template_words & found_words
    return len(overlap) / len(template_words) >= 0.5


def analyze_structure(text: str) -> StructureAnalysis:
    """
    Perform full structural analysis on a PRD document.
    Returns found sections, missing sections, and structural issues.
    """
    sections = parse_sections(text)
    missing_required, missing_optional = find_missing_sections(sections)
    issues: list[dict] = []

    # Check for empty sections
    for section in sections:
        if not section.content.strip():
            issues.append({
                "line": section.start_line,
                "severity": "warning",
                "code": "prd-empty-section",
                "message": f'Section "{section.name}" is empty',
                "source": "structure",
            })

    # Check for inconsistent heading levels
    if sections:
        levels = [s.level for s in sections]
        if levels[0] != 1 and levels[0] != 2:
            issues.append({
                "line": sections[0].start_line,
                "severity": "info",
                "code": "prd-heading-level",
                "message": "Document should start with a level 1 or 2 heading",
                "source": "structure",
            })

        # Detect skipped heading levels (e.g., ## followed by ####)
        for i in range(1, len(sections)):
            if sections[i].level > sections[i - 1].level + 1:
                issues.append({
                    "line": sections[i].start_line,
                    "severity": "info",
                    "code": "prd-heading-skip",
                    "message": (
                        f"Heading level jumped from {sections[i-1].level} "
                        f"to {sections[i].level} - consider using sequential levels"
                    ),
                    "source": "structure",
                })

    # Flag missing required sections
    for name in missing_required:
        issues.append({
            "line": 0,
            "severity": "warning",
            "code": "prd-missing-section",
            "message": f'Missing required section: "{name}"',
            "source": "structure",
            "suggestion": f'Add a "## {name}" section to your PRD',
        })

    return StructureAnalysis(
        sections=sections,
        missing_required=missing_required,
        missing_optional=missing_optional,
        issues=issues,
    )
