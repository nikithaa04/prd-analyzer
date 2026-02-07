import * as vscode from "vscode";
import { AISuggestion, AnalysisRequest } from "./types";

/**
 * Registers and handles all PRD Analyzer commands.
 */
export class PRDCommands {
  private sendRequest: (request: AnalysisRequest) => Promise<any>;

  constructor(sendRequest: (request: AnalysisRequest) => Promise<any>) {
    this.sendRequest = sendRequest;
  }

  /**
   * Register all commands with VSCode
   */
  registerCommands(context: vscode.ExtensionContext): void {
    context.subscriptions.push(
      vscode.commands.registerCommand(
        "prdAnalyzer.analyzePRD",
        () => this.analyzePRD()
      ),
      vscode.commands.registerCommand(
        "prdAnalyzer.generateSection",
        () => this.generateSection()
      ),
      vscode.commands.registerCommand(
        "prdAnalyzer.suggestMetrics",
        () => this.suggestMetrics()
      )
    );
  }

  /**
   * Analyze the current PRD document
   */
  private async analyzePRD(): Promise<void> {
    const editor = vscode.window.activeTextEditor;
    if (!editor) {
      vscode.window.showWarningMessage("No active document to analyze.");
      return;
    }

    const document = editor.document;
    if (document.languageId !== "markdown") {
      vscode.window.showWarningMessage(
        "PRD Analyzer works with Markdown files. Please open a .md file."
      );
      return;
    }

    await vscode.window.withProgress(
      {
        location: vscode.ProgressLocation.Notification,
        title: "Analyzing PRD...",
        cancellable: false,
      },
      async () => {
        try {
          const request: AnalysisRequest = {
            documentText: document.getText(),
            documentUri: document.uri.toString(),
            requestType: "full_analysis",
          };

          const response = await this.sendRequest(request);

          if (response?.result) {
            const { score, missingSections, summary } = response.result;

            // Show summary in info message
            const message = `PRD Score: ${score}/100 | ${missingSections.length} missing sections | ${summary}`;
            vscode.window.showInformationMessage(message);
          }
        } catch (error) {
          vscode.window.showErrorMessage(
            `PRD analysis failed: ${error instanceof Error ? error.message : "Unknown error"}`
          );
        }
      }
    );
  }

  /**
   * Generate a missing section template
   */
  private async generateSection(): Promise<void> {
    const editor = vscode.window.activeTextEditor;
    if (!editor) {
      vscode.window.showWarningMessage("No active document.");
      return;
    }

    // Get the list of missing sections first
    const request: AnalysisRequest = {
      documentText: editor.document.getText(),
      documentUri: editor.document.uri.toString(),
      requestType: "full_analysis",
    };

    try {
      const response = await this.sendRequest(request);
      const missingSections: string[] = response?.result?.missingSections ?? [];

      if (missingSections.length === 0) {
        vscode.window.showInformationMessage(
          "All standard PRD sections are present!"
        );
        return;
      }

      // Let the user pick which section to generate
      const selected = await vscode.window.showQuickPick(missingSections, {
        placeHolder: "Select a missing section to generate",
      });

      if (!selected) {
        return;
      }

      // Request section generation from the backend
      const genRequest: AnalysisRequest = {
        documentText: editor.document.getText(),
        documentUri: editor.document.uri.toString(),
        requestType: "generate_section",
        context: { sectionName: selected },
      };

      const genResponse = await this.sendRequest(genRequest);

      if (genResponse?.suggestions?.length > 0) {
        const suggestion: AISuggestion = genResponse.suggestions[0];
        await this.insertSectionAtCursor(editor, suggestion);
      }
    } catch (error) {
      vscode.window.showErrorMessage(
        `Section generation failed: ${error instanceof Error ? error.message : "Unknown error"}`
      );
    }
  }

  /**
   * Suggest success metrics for the PRD
   */
  private async suggestMetrics(): Promise<void> {
    const editor = vscode.window.activeTextEditor;
    if (!editor) {
      vscode.window.showWarningMessage("No active document.");
      return;
    }

    await vscode.window.withProgress(
      {
        location: vscode.ProgressLocation.Notification,
        title: "Generating metric suggestions...",
        cancellable: false,
      },
      async () => {
        try {
          const request: AnalysisRequest = {
            documentText: editor.document.getText(),
            documentUri: editor.document.uri.toString(),
            requestType: "suggest_metrics",
          };

          const response = await this.sendRequest(request);

          if (response?.suggestions?.length > 0) {
            // Show suggestions in a webview or quick pick
            const items = response.suggestions.map((s: AISuggestion) => ({
              label: s.title,
              detail: s.content,
              suggestion: s,
            }));

            const selected = await vscode.window.showQuickPick(items, {
              placeHolder: "Select metrics to insert",
              canPickMany: true,
            });

            if (selected && selected.length > 0) {
              const metricsText = selected
                .map((s: any) => `- ${s.suggestion.content}`)
                .join("\n");

              await editor.edit((editBuilder) => {
                editBuilder.insert(editor.selection.active, metricsText + "\n");
              });
            }
          } else {
            vscode.window.showInformationMessage(
              "No metric suggestions available. Add more context to your PRD."
            );
          }
        } catch (error) {
          vscode.window.showErrorMessage(
            `Metric suggestion failed: ${error instanceof Error ? error.message : "Unknown error"}`
          );
        }
      }
    );
  }

  /**
   * Insert a generated section at the cursor position
   */
  private async insertSectionAtCursor(
    editor: vscode.TextEditor,
    suggestion: AISuggestion
  ): Promise<void> {
    const position = editor.selection.active;
    const sectionText = `\n## ${suggestion.title}\n\n${suggestion.content}\n`;

    await editor.edit((editBuilder) => {
      editBuilder.insert(position, sectionText);
    });

    vscode.window.showInformationMessage(
      `Generated "${suggestion.title}" section`
    );
  }
}
