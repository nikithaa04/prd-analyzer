"""
PRD Analyzer Language Server
Implements the Language Server Protocol (LSP) to connect
the Python analysis engine with the VSCode extension.
"""

import os
import json
import asyncio
import logging
from dataclasses import asdict

from pygls.lsp.server import LanguageServer
from lsprotocol.types import (
    Diagnostic,
    DiagnosticSeverity,
    DidChangeTextDocumentParams,
    DidOpenTextDocumentParams,
    Position,
    Range,
    TextDocumentSyncKind,
    InitializeParams,
    TEXT_DOCUMENT_DID_OPEN,
    TEXT_DOCUMENT_DID_CHANGE,
)

from .analyzer import PRDAnalyzer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize the language server
server = LanguageServer("prd-analyzer", "v0.1.0")

# Global analyzer instance
analyzer: PRDAnalyzer | None = None


def get_analyzer() -> PRDAnalyzer:
    """Get or create the PRD analyzer instance."""
    global analyzer
    if analyzer is None:
        api_key = os.environ.get("ANTHROPIC_API_KEY", "")
        analyzer = PRDAnalyzer(api_key)
    return analyzer


# ----- Severity mapping -----

SEVERITY_MAP = {
    "error": DiagnosticSeverity.Error,
    "warning": DiagnosticSeverity.Warning,
    "info": DiagnosticSeverity.Information,
    "hint": DiagnosticSeverity.Hint,
}


# ----- LSP Event Handlers -----


@server.feature(TEXT_DOCUMENT_DID_OPEN)
async def did_open(params: DidOpenTextDocumentParams):
    """Analyze document when first opened."""
    document = params.text_document
    text = document.text
    uri = document.uri

    logger.info(f"Document opened: {uri}")
    get_analyzer()
    await _analyze_and_publish(uri, text)


@server.feature(TEXT_DOCUMENT_DID_CHANGE)
async def did_change(params: DidChangeTextDocumentParams):
    """Re-analyze document on changes."""
    uri = params.text_document.uri
    # With full sync, the entire content is in the first change
    if params.content_changes:
        text = params.content_changes[0].text
        await _analyze_and_publish(uri, text)


# ----- Custom Request Handlers -----


@server.command("prd/analyze")
async def handle_analyze_request(ls: LanguageServer, args):
    """Handle a full analysis request from the extension."""
    if not args or len(args) == 0:
        return {"error": "No analysis request provided"}

    request = args[0] if isinstance(args, list) else args

    document_text = request.get("documentText", "")
    request_type = request.get("requestType", "full_analysis")
    context = request.get("context", {})

    engine = get_analyzer()

    if request_type == "full_analysis":
        result = await engine.analyze_with_ai(document_text)
        return {
            "result": {
                "sections": result.sections,
                "diagnostics": result.diagnostics,
                "missingSections": result.missing_sections,
                "score": result.score,
                "summary": result.summary,
            },
            "suggestions": result.suggestions or [],
            "processingTimeMs": result.processing_time_ms,
        }

    elif request_type == "generate_section":
        section_name = context.get("sectionName", "")
        suggestions = await engine.generate_section(section_name, document_text)
        return {"suggestions": suggestions}

    elif request_type == "suggest_metrics":
        suggestions = await engine.suggest_metrics(document_text)
        return {"suggestions": suggestions}

    elif request_type == "suggest_edge_cases":
        suggestions = await engine.suggest_edge_cases(document_text)
        return {"suggestions": suggestions}

    return {"error": f"Unknown request type: {request_type}"}


# ----- Internal Helpers -----


async def _analyze_and_publish(uri: str, text: str):
    """Run analysis and publish diagnostics to the editor."""
    engine = get_analyzer()
    result = engine.analyze(text)

    diagnostics = []
    for diag in result.diagnostics:
        line = max(0, diag.get("line", 0))
        col = max(0, diag.get("column", 0))
        end_col = diag.get("endColumn", col + 1)
        severity = SEVERITY_MAP.get(
            diag.get("severity", "info"), DiagnosticSeverity.Information
        )

        message = diag.get("message", "")
        suggestion = diag.get("suggestion")
        if suggestion:
            message += f"\n💡 {suggestion}"

        diagnostics.append(
            Diagnostic(
                range=Range(
                    start=Position(line=line, character=col),
                    end=Position(line=line, character=end_col),
                ),
                message=message,
                severity=severity,
                source=f"PRD Analyzer ({diag.get('source', 'general')})",
                code=diag.get("code", ""),
            )
        )

    server.publish_diagnostics(uri, diagnostics)
    logger.info(
        f"Published {len(diagnostics)} diagnostics for {uri} "
        f"(score: {result.score}/100)"
    )


def main():
    """Entry point for the language server."""
    logger.info("Starting PRD Analyzer Language Server...")
    server.start_io()


if __name__ == "__main__":
    main()
