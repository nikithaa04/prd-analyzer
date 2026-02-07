"""
Main PRD Analyzer Engine
Orchestrates structure analysis, quality checks, and AI suggestions.
"""

import time
import logging
from dataclasses import dataclass, asdict

from .structure import analyze_structure, StructureAnalysis
from .quality import analyze_quality, QualityIssue
from .ai_suggestions import AIAnalyzer, AISuggestion
from .templates import get_section_template

logger = logging.getLogger(__name__)


@dataclass
class AnalysisResult:
    """Complete analysis result combining all analyzers."""
    sections: list[dict]
    diagnostics: list[dict]
    missing_sections: list[str]
    score: int
    summary: str
    suggestions: list[dict] | None = None
    processing_time_ms: float = 0


class PRDAnalyzer:
    """
    Main analyzer that orchestrates all PRD analysis components.
    """

    def __init__(self, api_key: str | None = None):
        self.ai = AIAnalyzer(api_key)

    def analyze(self, text: str) -> AnalysisResult:
        """
        Run the full analysis pipeline (structural + quality).
        Does not include AI suggestions (those are async).
        """
        start = time.time()

        # Run structural analysis
        structure = analyze_structure(text)

        # Run quality analysis
        quality_issues = analyze_quality(text)

        # Combine diagnostics
        diagnostics = []

        # Add structural issues
        for issue in structure.issues:
            diagnostics.append({
                "line": issue["line"],
                "column": 0,
                "severity": issue["severity"],
                "message": issue["message"],
                "code": issue["code"],
                "source": issue["source"],
                "suggestion": issue.get("suggestion"),
            })

        # Add quality issues
        for issue in quality_issues:
            diagnostics.append({
                "line": issue.line,
                "column": issue.column,
                "endColumn": issue.end_column,
                "severity": issue.severity,
                "message": issue.message,
                "code": issue.code,
                "source": issue.source,
                "suggestion": issue.suggestion,
            })

        # Calculate quality score
        score = self._calculate_score(structure, quality_issues)

        # Build section list
        sections = [
            {
                "name": s.name,
                "heading": s.heading,
                "startLine": s.start_line,
                "endLine": s.end_line,
                "level": s.level,
            }
            for s in structure.sections
        ]

        # Build summary
        all_missing = structure.missing_required + structure.missing_optional
        warning_count = sum(1 for d in diagnostics if d["severity"] == "warning")
        summary = (
            f"Score: {score}/100 | "
            f"{len(all_missing)} missing sections | "
            f"{warning_count} warnings | "
            f"{len(quality_issues)} quality issues"
        )

        elapsed = (time.time() - start) * 1000

        return AnalysisResult(
            sections=sections,
            diagnostics=diagnostics,
            missing_sections=all_missing,
            score=score,
            summary=summary,
            processing_time_ms=elapsed,
        )

    async def analyze_with_ai(self, text: str) -> AnalysisResult:
        """
        Run full analysis including AI-powered suggestions.
        """
        # Start with the basic analysis
        result = self.analyze(text)

        if not self.ai.is_available:
            logger.info("AI suggestions skipped - no API key configured")
            return result

        try:
            # Get AI improvement suggestions
            suggestions = await self.ai.analyze_improvements(
                text, result.diagnostics
            )
            result.suggestions = [asdict(s) for s in suggestions]
        except Exception as e:
            logger.error(f"AI analysis failed: {e}")
            # Return results without AI suggestions
            result.suggestions = []

        return result

    async def generate_section(
        self, section_name: str, document_text: str
    ) -> list[dict]:
        """Generate content for a missing section."""
        if not self.ai.is_available:
            # Fall back to template
            template = get_section_template(section_name)
            if template:
                return [
                    asdict(
                        AISuggestion(
                            type="section_template",
                            title=section_name,
                            content=template.example_content,
                            target_section=section_name,
                            confidence=0.5,
                        )
                    )
                ]
            return []

        try:
            suggestion = await self.ai.generate_section(section_name, document_text)
            return [asdict(suggestion)]
        except Exception as e:
            logger.error(f"Section generation failed: {e}")
            # Fall back to template
            template = get_section_template(section_name)
            if template:
                return [
                    asdict(
                        AISuggestion(
                            type="section_template",
                            title=section_name,
                            content=template.example_content,
                            target_section=section_name,
                            confidence=0.5,
                        )
                    )
                ]
            return []

    async def suggest_metrics(self, document_text: str) -> list[dict]:
        """Suggest success metrics for the PRD."""
        if not self.ai.is_available:
            return []

        try:
            suggestions = await self.ai.suggest_metrics(document_text)
            return [asdict(s) for s in suggestions]
        except Exception as e:
            logger.error(f"Metric suggestion failed: {e}")
            return []

    async def suggest_edge_cases(self, document_text: str) -> list[dict]:
        """Suggest edge cases for the PRD."""
        if not self.ai.is_available:
            return []

        try:
            suggestions = await self.ai.suggest_edge_cases(document_text)
            return [asdict(s) for s in suggestions]
        except Exception as e:
            logger.error(f"Edge case suggestion failed: {e}")
            return []

    def _calculate_score(
        self,
        structure: StructureAnalysis,
        quality_issues: list[QualityIssue],
    ) -> int:
        """
        Calculate a 0-100 quality score for the PRD.
        Weights: structure (40%), content quality (40%), completeness (20%).
        """
        max_score = 100

        # Structure score (40 points)
        structure_score = 40
        structure_score -= len(structure.missing_required) * 5  # -5 per missing required
        structure_score -= len(structure.missing_optional) * 2  # -2 per missing optional
        empty_sections = sum(
            1 for i in structure.issues if i["code"] == "prd-empty-section"
        )
        structure_score -= empty_sections * 3  # -3 per empty section
        structure_score = max(0, structure_score)

        # Quality score (40 points)
        quality_score = 40
        vague_count = sum(1 for i in quality_issues if i.code == "prd-vague-language")
        quality_score -= vague_count * 2  # -2 per vague language instance
        placeholder_count = sum(1 for i in quality_issues if "placeholder" in i.code)
        quality_score -= placeholder_count * 3  # -3 per placeholder
        incomplete_stories = sum(
            1 for i in quality_issues if i.code == "prd-incomplete-user-story"
        )
        quality_score -= incomplete_stories * 3  # -3 per incomplete user story
        quality_score = max(0, quality_score)

        # Completeness score (20 points)
        completeness_score = 20
        no_metrics = any(i.code == "prd-no-metrics" for i in quality_issues)
        if no_metrics:
            completeness_score -= 10
        too_short = any(i.code == "prd-too-short" for i in quality_issues)
        if too_short:
            completeness_score -= 10
        completeness_score = max(0, completeness_score)

        total = structure_score + quality_score + completeness_score
        return min(max_score, max(0, total))
