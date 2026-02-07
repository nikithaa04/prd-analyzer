import * as vscode from "vscode";
import { PRDDiagnostic, PRDSeverity } from "./types";

/**
 * Manages VSCode diagnostics for PRD analysis results.
 * Converts PRD diagnostics into native VSCode diagnostic entries.
 */
export class PRDDiagnosticsProvider {
  private diagnosticCollection: vscode.DiagnosticCollection;

  constructor() {
    this.diagnosticCollection =
      vscode.languages.createDiagnosticCollection("prd-analyzer");
  }

  /**
   * Update diagnostics for a document based on analysis results
   */
  updateDiagnostics(
    document: vscode.TextDocument,
    prdDiagnostics: PRDDiagnostic[]
  ): void {
    const vscodeDiagnostics = prdDiagnostics.map((diag) =>
      this.convertDiagnostic(document, diag)
    );
    this.diagnosticCollection.set(document.uri, vscodeDiagnostics);
  }

  /**
   * Clear diagnostics for a document
   */
  clearDiagnostics(document: vscode.TextDocument): void {
    this.diagnosticCollection.delete(document.uri);
  }

  /**
   * Clear all diagnostics
   */
  clearAll(): void {
    this.diagnosticCollection.clear();
  }

  /**
   * Convert a PRD diagnostic to a VSCode diagnostic
   */
  private convertDiagnostic(
    document: vscode.TextDocument,
    diag: PRDDiagnostic
  ): vscode.Diagnostic {
    const startLine = Math.max(0, diag.line);
    const endLine = diag.endLine ?? diag.line;
    const startCol = diag.column;
    const endCol = diag.endColumn ?? document.lineAt(endLine).text.length;

    const range = new vscode.Range(
      new vscode.Position(startLine, startCol),
      new vscode.Position(endLine, endCol)
    );

    const severity = this.mapSeverity(diag.severity);
    const diagnostic = new vscode.Diagnostic(range, diag.message, severity);

    diagnostic.code = diag.code;
    diagnostic.source = `PRD Analyzer (${diag.source})`;

    // If there's a suggestion, add it as a related information link
    if (diag.suggestion) {
      diagnostic.relatedInformation = [
        new vscode.DiagnosticRelatedInformation(
          new vscode.Location(document.uri, range),
          `Suggestion: ${diag.suggestion}`
        ),
      ];
    }

    return diagnostic;
  }

  /**
   * Map PRD severity to VSCode diagnostic severity
   */
  private mapSeverity(severity: PRDSeverity): vscode.DiagnosticSeverity {
    switch (severity) {
      case PRDSeverity.Error:
        return vscode.DiagnosticSeverity.Error;
      case PRDSeverity.Warning:
        return vscode.DiagnosticSeverity.Warning;
      case PRDSeverity.Info:
        return vscode.DiagnosticSeverity.Information;
      case PRDSeverity.Hint:
        return vscode.DiagnosticSeverity.Hint;
    }
  }

  dispose(): void {
    this.diagnosticCollection.dispose();
  }
}
