"""
PRD template definitions and section requirements.
Defines what a well-structured PRD should contain.
"""

from dataclasses import dataclass


@dataclass
class SectionTemplate:
    """Template for a standard PRD section."""
    name: str
    description: str
    required: bool
    example_content: str
    checklist: list[str]


# Standard PRD sections with templates and guidance
PRD_SECTIONS: list[SectionTemplate] = [
    SectionTemplate(
        name="Problem Statement",
        description="Clearly defines the problem being solved and why it matters.",
        required=True,
        example_content=(
            "## Problem Statement\n\n"
            "**Background:** [Context about the current situation]\n\n"
            "**Problem:** [Clear description of the pain point]\n\n"
            "**Impact:** [Who is affected and how severely]\n\n"
            "**Evidence:** [Data, user feedback, or research supporting this problem]\n"
        ),
        checklist=[
            "Describes WHO has the problem",
            "Explains WHAT the problem is",
            "Quantifies the IMPACT",
            "Includes supporting EVIDENCE or data",
        ],
    ),
    SectionTemplate(
        name="Goals & Objectives",
        description="Measurable goals that define success for this initiative.",
        required=True,
        example_content=(
            "## Goals & Objectives\n\n"
            "### Primary Goal\n"
            "[One sentence describing the overarching goal]\n\n"
            "### Objectives\n"
            "1. [Specific, measurable objective with target]\n"
            "2. [Specific, measurable objective with target]\n\n"
            "### Non-Goals\n"
            "- [What this project explicitly will NOT address]\n"
        ),
        checklist=[
            "Goals are specific and measurable",
            "Includes clear non-goals",
            "Objectives have quantified targets",
            "Aligned with company/team OKRs",
        ],
    ),
    SectionTemplate(
        name="User Stories",
        description="User stories in standard format describing key use cases.",
        required=True,
        example_content=(
            "## User Stories\n\n"
            "### P0 (Must Have)\n"
            "- As a [role], I want [capability], so that [benefit]\n"
            "  - Acceptance Criteria: [specific testable criteria]\n\n"
            "### P1 (Should Have)\n"
            "- As a [role], I want [capability], so that [benefit]\n"
            "  - Acceptance Criteria: [specific testable criteria]\n"
        ),
        checklist=[
            "Uses 'As a [role], I want [action], so that [benefit]' format",
            "Includes acceptance criteria for each story",
            "Stories are prioritized (P0/P1/P2)",
            "Covers primary and secondary user personas",
        ],
    ),
    SectionTemplate(
        name="Success Metrics",
        description="Quantifiable metrics to measure the success of this feature.",
        required=True,
        example_content=(
            "## Success Metrics\n\n"
            "| Metric | Current | Target | Timeline |\n"
            "|--------|---------|--------|----------|\n"
            "| [KPI name] | [baseline] | [target value] | [timeframe] |\n\n"
            "### Leading Indicators\n"
            "- [Early signal metric]\n\n"
            "### Guardrail Metrics\n"
            "- [Metric that should NOT degrade]\n"
        ),
        checklist=[
            "Metrics are quantifiable with specific targets",
            "Includes baseline/current values",
            "Has a measurement timeline",
            "Includes guardrail metrics",
        ],
    ),
    SectionTemplate(
        name="Scope",
        description="Defines what is in-scope and out-of-scope for the MVP.",
        required=True,
        example_content=(
            "## Scope\n\n"
            "### In Scope (MVP)\n"
            "- [Feature/capability 1]\n"
            "- [Feature/capability 2]\n\n"
            "### Out of Scope\n"
            "- [Explicitly excluded item] - Reason: [why excluded]\n\n"
            "### Future Considerations\n"
            "- [Potential V2 features]\n"
        ),
        checklist=[
            "Clearly separates in-scope vs out-of-scope",
            "Out-of-scope items include reasoning",
            "MVP scope is realistic for timeline",
            "Future considerations are documented",
        ],
    ),
    SectionTemplate(
        name="Solution Overview",
        description="High-level description of the proposed solution approach.",
        required=True,
        example_content=(
            "## Solution Overview\n\n"
            "### Approach\n"
            "[High-level description of the solution]\n\n"
            "### Key Design Decisions\n"
            "1. **[Decision]:** [Rationale]\n\n"
            "### Alternatives Considered\n"
            "| Option | Pros | Cons | Decision |\n"
            "|--------|------|------|----------|\n"
        ),
        checklist=[
            "Describes the overall approach clearly",
            "Documents key design decisions with rationale",
            "Lists alternatives considered",
            "Explains why this approach was chosen",
        ],
    ),
    SectionTemplate(
        name="Technical Requirements",
        description="Technical specifications and implementation constraints.",
        required=True,
        example_content=(
            "## Technical Requirements\n\n"
            "### Architecture\n"
            "[Overview of technical architecture]\n\n"
            "### API Changes\n"
            "- [New/modified endpoints]\n\n"
            "### Data Model\n"
            "- [Schema changes]\n\n"
            "### Performance Requirements\n"
            "- Latency: [target]\n"
            "- Throughput: [target]\n"
        ),
        checklist=[
            "Includes architecture overview",
            "Documents API changes",
            "Specifies performance requirements",
            "Lists data model changes",
        ],
    ),
    SectionTemplate(
        name="Edge Cases & Error Handling",
        description="Known edge cases and how the system should handle errors.",
        required=True,
        example_content=(
            "## Edge Cases & Error Handling\n\n"
            "| Scenario | Expected Behavior | Severity |\n"
            "|----------|-------------------|----------|\n"
            "| [edge case] | [how system responds] | [high/med/low] |\n\n"
            "### Error States\n"
            "- [Error condition]: [User-facing message and recovery path]\n"
        ),
        checklist=[
            "Lists known edge cases",
            "Defines expected behavior for each",
            "Includes error messages and recovery paths",
            "Covers failure modes for dependencies",
        ],
    ),
    SectionTemplate(
        name="Dependencies",
        description="External dependencies, team dependencies, and blockers.",
        required=False,
        example_content=(
            "## Dependencies\n\n"
            "### Team Dependencies\n"
            "- [Team] - [What's needed] - Status: [status]\n\n"
            "### External Dependencies\n"
            "- [Service/API] - [Version/requirement]\n\n"
            "### Blockers\n"
            "- [Current blockers and mitigation plan]\n"
        ),
        checklist=[
            "Lists team dependencies with owners",
            "Documents external service dependencies",
            "Identifies current blockers",
            "Includes mitigation plans for dependencies",
        ],
    ),
    SectionTemplate(
        name="Timeline & Milestones",
        description="Implementation timeline with key milestones and deliverables.",
        required=True,
        example_content=(
            "## Timeline & Milestones\n\n"
            "| Phase | Milestone | Target Date | Owner |\n"
            "|-------|-----------|-------------|-------|\n"
            "| Design | Design review complete | [date] | [owner] |\n"
            "| Build | MVP feature complete | [date] | [owner] |\n"
            "| Test | QA sign-off | [date] | [owner] |\n"
            "| Launch | GA release | [date] | [owner] |\n"
        ),
        checklist=[
            "Includes specific dates or timeframes",
            "Milestones have clear deliverables",
            "Owners are assigned to each milestone",
            "Includes QA and launch phases",
        ],
    ),
    SectionTemplate(
        name="Risks & Mitigations",
        description="Known risks and their mitigation strategies.",
        required=True,
        example_content=(
            "## Risks & Mitigations\n\n"
            "| Risk | Probability | Impact | Mitigation |\n"
            "|------|-------------|--------|------------|\n"
            "| [risk description] | High/Med/Low | High/Med/Low | [mitigation plan] |\n"
        ),
        checklist=[
            "Risks are categorized by probability and impact",
            "Each risk has a mitigation plan",
            "Technical and business risks are covered",
            "Includes contingency plans for high-impact risks",
        ],
    ),
    SectionTemplate(
        name="Open Questions",
        description="Unresolved questions that need answers before or during implementation.",
        required=False,
        example_content=(
            "## Open Questions\n\n"
            "| # | Question | Owner | Status | Resolution |\n"
            "|---|----------|-------|--------|------------|\n"
            "| 1 | [question] | [owner] | Open | - |\n"
        ),
        checklist=[
            "Questions have assigned owners",
            "Status is tracked (Open/In Progress/Resolved)",
            "Resolutions are documented when answered",
            "Blocking questions are flagged",
        ],
    ),
]


def get_section_template(section_name: str) -> SectionTemplate | None:
    """Find a section template by name (case-insensitive, partial match)."""
    name_lower = section_name.lower()
    for section in PRD_SECTIONS:
        if name_lower in section.name.lower() or section.name.lower() in name_lower:
            return section
    return None


def get_required_sections() -> list[str]:
    """Get list of required section names."""
    return [s.name for s in PRD_SECTIONS if s.required]


def get_all_section_names() -> list[str]:
    """Get list of all section names."""
    return [s.name for s in PRD_SECTIONS]
