/**
 * Shared types for the PRD Analyzer extension
 */

/** Severity levels for PRD diagnostics */
export enum PRDSeverity {
  Error = "error",
  Warning = "warning",
  Info = "info",
  Hint = "hint",
}

/** A detected section in the PRD document */
export interface PRDSection {
  name: string;
  heading: string;
  startLine: number;
  endLine: number;
  level: number; // heading level (1-6)
  content: string;
}

/** A diagnostic issue found in the PRD */
export interface PRDDiagnostic {
  line: number;
  column: number;
  endLine?: number;
  endColumn?: number;
  severity: PRDSeverity;
  message: string;
  code: string;
  source: string; // e.g., "structure", "quality", "ai"
  suggestion?: string;
}

/** Result of a full PRD analysis */
export interface PRDAnalysisResult {
  sections: PRDSection[];
  diagnostics: PRDDiagnostic[];
  missingSections: string[];
  score: number; // 0-100 quality score
  summary: string;
}

/** AI suggestion from the backend */
export interface AISuggestion {
  type: "section_template" | "metrics" | "edge_cases" | "improvement";
  title: string;
  content: string;
  targetSection?: string;
  confidence: number;
}

/** Request to the Python backend */
export interface AnalysisRequest {
  documentText: string;
  documentUri: string;
  requestType: "full_analysis" | "suggest_metrics" | "generate_section" | "suggest_edge_cases";
  context?: Record<string, string>;
}

/** Response from the Python backend */
export interface AnalysisResponse {
  result: PRDAnalysisResult;
  suggestions?: AISuggestion[];
  processingTimeMs: number;
}

/** Standard PRD template sections */
export const PRD_TEMPLATE_SECTIONS = [
  "Problem Statement",
  "Goals & Objectives",
  "User Stories",
  "Success Metrics",
  "Scope",
  "Solution Overview",
  "Technical Requirements",
  "Design & UX",
  "Edge Cases & Error Handling",
  "Dependencies",
  "Timeline & Milestones",
  "Risks & Mitigations",
  "Open Questions",
] as const;

export type PRDTemplateSection = (typeof PRD_TEMPLATE_SECTIONS)[number];
