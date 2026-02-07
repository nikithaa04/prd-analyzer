import * as vscode from "vscode";
import * as path from "path";
import * as fs from "fs";
import {
  LanguageClient,
  LanguageClientOptions,
  ServerOptions,
} from "vscode-languageclient/node";
import { PRDDiagnosticsProvider } from "./diagnostics";
import { PRDCommands } from "./commands";
import { AnalysisRequest, PRDDiagnostic, PRDAnalysisResult, PRDSeverity } from "./types";

let client: LanguageClient | undefined;
let diagnosticsProvider: PRDDiagnosticsProvider;
let analysisDebounceTimer: NodeJS.Timeout | undefined;

/**
 * Extension activation entry point.
 * Sets up the language client, diagnostics provider, commands, and listeners.
 */
export async function activate(
  context: vscode.ExtensionContext
): Promise<void> {
  console.log("PRD Analyzer is activating...");

  // Initialize diagnostics provider
  diagnosticsProvider = new PRDDiagnosticsProvider();
  context.subscriptions.push({ dispose: () => diagnosticsProvider.dispose() });

  // Start the Python language server
  const config = vscode.workspace.getConfiguration("prdAnalyzer");
  const configuredPython = config.get<string>("pythonPath", "python3");
  const backendDir = path.join(context.extensionPath, "..", "backend");
  const venvPython = path.join(backendDir, ".venv", "bin", "python");
  const pythonPath = fs.existsSync(venvPython) ? venvPython : configuredPython;
  const serverModule = path.join(backendDir, "server", "main.py");

  try {
    await startLanguageServer(context, pythonPath, serverModule);
  } catch (error) {
    console.warn(
      "Language server failed to start, falling back to local analysis:",
      error
    );
    vscode.window.showWarningMessage(
      "PRD Analyzer: Python backend not available. Using local analysis only. " +
      "Run `pip install -r backend/requirements.txt` to enable full features."
    );
  }

  // Register commands - use local analysis as fallback
  const commands = new PRDCommands(sendAnalysisRequest);
  commands.registerCommands(context);

  // Register document change listener for real-time analysis
  const analysisDelay = config.get<number>("analysisDelay", 1000);

  context.subscriptions.push(
    vscode.workspace.onDidChangeTextDocument((event) => {
      if (event.document.languageId === "markdown") {
        debounceAnalysis(event.document, analysisDelay);
      }
    })
  );

  // Analyze on document open
  context.subscriptions.push(
    vscode.workspace.onDidOpenTextDocument((document) => {
      if (document.languageId === "markdown") {
        runLocalAnalysis(document);
      }
    })
  );

  // Analyze currently open markdown documents
  if (vscode.window.activeTextEditor?.document.languageId === "markdown") {
    runLocalAnalysis(vscode.window.activeTextEditor.document);
  }

  // Register status bar item
  const statusBarItem = vscode.window.createStatusBarItem(
    vscode.StatusBarAlignment.Right,
    100
  );
  statusBarItem.command = "prdAnalyzer.analyzePRD";
  statusBarItem.text = "$(checklist) PRD Analyzer";
  statusBarItem.tooltip = "Click to analyze PRD";
  statusBarItem.show();
  context.subscriptions.push(statusBarItem);

  console.log("PRD Analyzer activated successfully");
}

/**
 * Start the Python language server
 */
async function startLanguageServer(
  context: vscode.ExtensionContext,
  pythonPath: string,
  serverModule: string
): Promise<void> {
  const serverOptions: ServerOptions = {
    command: pythonPath,
    args: [serverModule],
    options: {
      env: {
        ...process.env,
        ANTHROPIC_API_KEY:
          vscode.workspace
            .getConfiguration("prdAnalyzer")
            .get<string>("anthropicApiKey") || process.env.ANTHROPIC_API_KEY || "",
      },
    },
  };

  const clientOptions: LanguageClientOptions = {
    documentSelector: [{ scheme: "file", language: "markdown" }],
    synchronize: {
      configurationSection: "prdAnalyzer",
    },
  };

  client = new LanguageClient(
    "prdAnalyzer",
    "PRD Analyzer Language Server",
    serverOptions,
    clientOptions
  );

  await client.start();
}

/**
 * Send an analysis request to the language server or run locally
 */
async function sendAnalysisRequest(request: AnalysisRequest): Promise<any> {
  if (client) {
    return client.sendRequest("prd/analyze", request);
  }

  // Fallback: run local (non-AI) analysis
  const document = vscode.workspace.textDocuments.find(
    (d) => d.uri.toString() === request.documentUri
  );
  if (document) {
    return { result: runLocalAnalysisSync(document.getText()) };
  }
  return null;
}

/**
 * Debounce analysis to avoid excessive processing during rapid edits
 */
function debounceAnalysis(
  document: vscode.TextDocument,
  delay: number
): void {
  if (analysisDebounceTimer) {
    clearTimeout(analysisDebounceTimer);
  }
  analysisDebounceTimer = setTimeout(() => {
    runLocalAnalysis(document);
  }, delay);
}

/**
 * Run local (non-AI) analysis on a document and update diagnostics.
 * This provides basic structural and quality checks without the backend.
 */
function runLocalAnalysis(document: vscode.TextDocument): void {
  const text = document.getText();
  const result = runLocalAnalysisSync(text);
  diagnosticsProvider.updateDiagnostics(document, result.diagnostics);
}

/**
 * Synchronous local analysis that checks for common PRD issues.
 * This runs entirely in the extension without the Python backend.
 */
function runLocalAnalysisSync(text: string): PRDAnalysisResult {
  const lines = text.split("\n");
  const diagnostics: PRDDiagnostic[] = [];
  const foundSections: string[] = [];

  // Required PRD sections (normalized to lowercase for matching)
  const requiredSections = [
    "problem statement",
    "goals",
    "objectives",
    "user stories",
    "success metrics",
    "scope",
    "solution",
    "technical requirements",
    "edge cases",
    "error handling",
    "timeline",
    "milestones",
    "risks",
  ];

  // Vague language patterns to flag
  const vaguePatterns = [
    { pattern: /\bimprove\b/gi, msg: "\"improve\" - specify how and by how much" },
    { pattern: /\bbetter\b/gi, msg: "\"better\" - define measurable criteria" },
    { pattern: /\bfaster\b/gi, msg: "\"faster\" - include specific performance targets" },
    { pattern: /\beasier\b/gi, msg: "\"easier\" - describe the specific UX improvement" },
    { pattern: /\bmore efficient\b/gi, msg: "\"more efficient\" - quantify the efficiency gain" },
    { pattern: /\bsimple\b/gi, msg: "\"simple\" - define what simple means in this context" },
    { pattern: /\bvarious\b/gi, msg: "\"various\" - list the specific items" },
    { pattern: /\betc\.?\b/gi, msg: "\"etc\" - enumerate all items explicitly" },
    { pattern: /\band so on\b/gi, msg: "\"and so on\" - list all items explicitly" },
    { pattern: /\bsomehow\b/gi, msg: "\"somehow\" - specify the mechanism" },
    { pattern: /\bshould be\s+\w+\b/gi, msg: "vague requirement - add acceptance criteria" },
  ];

  // User story pattern check
  const userStoryPattern = /as an?\s+.+,\s*i want\s+.+,?\s*so that\s+.+/i;
  const partialUserStory = /as an?\s+.+/i;

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const trimmed = line.trim();

    // Track found sections from headings
    if (trimmed.startsWith("#")) {
      const headingText = trimmed.replace(/^#+\s*/, "").toLowerCase();
      foundSections.push(headingText);
    }

    // Check for vague language
    for (const { pattern, msg } of vaguePatterns) {
      pattern.lastIndex = 0; // Reset regex state
      let match;
      while ((match = pattern.exec(line)) !== null) {
        diagnostics.push({
          line: i,
          column: match.index,
          endColumn: match.index + match[0].length,
          severity: PRDSeverity.Warning,
          message: `Vague language detected: ${msg}`,
          code: "prd-vague-language",
          source: "quality",
          suggestion: `Replace with specific, measurable language`,
        });
      }
    }

    // Check for incomplete user stories
    if (partialUserStory.test(trimmed) && !userStoryPattern.test(trimmed)) {
      diagnostics.push({
        line: i,
        column: 0,
        severity: PRDSeverity.Warning,
        message:
          'Incomplete user story. Use format: "As a [role], I want [action], so that [benefit]"',
        code: "prd-incomplete-user-story",
        source: "quality",
        suggestion:
          'Complete the user story with "I want..." and "So that..." clauses',
      });
    }

    // Check for TODO/TBD/placeholder markers
    if (/\b(TODO|TBD|TBC|FIXME|PLACEHOLDER|XXX)\b/.test(trimmed)) {
      diagnostics.push({
        line: i,
        column: 0,
        severity: PRDSeverity.Info,
        message: "Unresolved placeholder found - needs completion before review",
        code: "prd-placeholder",
        source: "quality",
      });
    }
  }

  // Check for missing sections
  const missingSections: string[] = [];
  for (const required of requiredSections) {
    const found = foundSections.some(
      (s) => s.includes(required) || required.includes(s)
    );
    if (!found) {
      missingSections.push(required);

      diagnostics.push({
        line: 0,
        column: 0,
        severity: PRDSeverity.Warning,
        message: `Missing recommended section: "${required}"`,
        code: "prd-missing-section",
        source: "structure",
        suggestion: `Add a "## ${required}" section to your PRD`,
      });
    }
  }

  // Calculate quality score
  const maxScore = 100;
  const sectionPenalty = missingSections.length * 5;
  const vagueLanguagePenalty =
    diagnostics.filter((d) => d.code === "prd-vague-language").length * 2;
  const placeholderPenalty =
    diagnostics.filter((d) => d.code === "prd-placeholder").length * 3;
  const score = Math.max(
    0,
    maxScore - sectionPenalty - vagueLanguagePenalty - placeholderPenalty
  );

  return {
    sections: [],
    diagnostics,
    missingSections,
    score,
    summary: `Found ${diagnostics.length} issues across structure and content quality`,
  };
}

/**
 * Extension deactivation
 */
export async function deactivate(): Promise<void> {
  if (analysisDebounceTimer) {
    clearTimeout(analysisDebounceTimer);
  }
  if (client) {
    await client.stop();
  }
}
