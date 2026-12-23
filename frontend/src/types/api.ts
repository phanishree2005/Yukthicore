export interface ToolAvailability {
  available: boolean;
  version?: string | null;
  path?: string | null;
  notes?: string | null;
}

export interface HealthResponse {
  status: string;
  app_name: string;
  version: string;
  environment: Record<string, string>;
  toolchains: Record<string, ToolAvailability>;
  llm_configured: boolean;
  llm_provider: string;
}

export interface LanguageDescriptor {
  id: string;
  name: string;
  extensions: string[];
  support_level: "full" | "partial" | "static_only" | "planned";
  capabilities: Record<string, boolean>;
  notes?: string | null;
}

export interface FunctionInfo {
  name: string;
  start_line: number;
  end_line: number;
  args: string[];
  cyclomatic_complexity: number;
  max_nesting_depth: number;
  num_lines: number;
  calls: string[];
  has_docstring: boolean;
}

export interface QualityFinding {
  category: string;
  severity: "info" | "warning" | "high";
  line: number;
  title: string;
  detail: string;
  recommendation: string;
}

export interface PatternObservation {
  pattern_type: string;
  line: number;
  evidence: string;
  confidence: "low" | "medium";
  explanation: string;
  recommendation: string;
}

export interface AnalyzeResponse {
  detected_language: string;
  detection_confidence: number;
  detection_reason: string;
  structure: {
    language: string;
    parse_success: boolean;
    parser_used: string;
    syntax_errors: { line: number; column: number; message: string }[];
    functions: FunctionInfo[];
    classes: { name: string; start_line: number; end_line: number; methods: string[] }[];
    imports: string[];
    total_lines: number;
    code_lines: number;
    comment_lines: number;
    blank_lines: number;
    max_nesting_depth: number;
  };
  intelligence: {
    status: string;
    maintainability_note: string;
    avg_cyclomatic_complexity: number;
    max_cyclomatic_complexity: number;
    duplication_blocks: number;
    nested_loop_count: number;
    findings: QualityFinding[];
    recommendations: string[];
  };
  ai_patterns: {
    disclaimer: string;
    heuristic_indicator_level: "minimal" | "moderate" | "elevated";
    observations: PatternObservation[];
    readability_recommendations: string[];
  };
}

export interface HumanizeResponse {
  language: string;
  mode: string;
  mode_label: string;
  engine_used: string;
  transformed_code: string;
  syntax_valid: boolean;
  completeness_verified: boolean;
  semantic_equivalence_note: string;
  explanations: { category: string; description: string; line_reference?: number | null }[];
  diff: {
    added_lines: number;
    removed_lines: number;
    modified_lines: number;
    unified_diff: string;
  };
}

export interface OptimizeResponse {
  language: string;
  engine_used: string;
  original_code: string;
  suggested_code: string;
  completeness_verified: boolean;
  explanations: string[];
  opportunities: {
    category: string;
    severity: "info" | "warning" | "high";
    line: number;
    title: string;
    detail: string;
    theoretical_impact: string;
    suggestion: string;
  }[];
  theoretical_summary: string;
  diff?: {
    added_lines: number;
    removed_lines: number;
    modified_lines: number;
    unified_diff: string;
  } | null;
  validation?: ValidationResponse | null;
  measurement_disclaimer: string;
}

export interface ValidationResponse {
  language: string;
  syntax_valid: boolean;
  compilation_status: string;
  compilation_details?: string | null;
  test_status: string;
  behavioral_comparison: string;
  case_results: {
    name: string;
    stdin: string;
    original_exit_code: number;
    transformed_exit_code: number;
    original_stdout: string;
    transformed_stdout: string;
    matched: boolean;
  }[];
  validation_limitations: string[];
}

export interface CompilerAnalysisResponse {
  language: string;
  parser_used: string;
  ast_tree?: Record<string, unknown> | null;
  ast_text: string;
  diagnostics: { severity: string; line: number; column: number; message: string; source: string }[];
  optimization_observations: string[];
  toolchain_status: Record<string, ToolAvailability>;
}

export interface IRResponse {
  language: string;
  ir_kind: string;
  available: boolean;
  ir_text?: string | null;
  toolchain_used?: string | null;
  unavailable_reason?: string | null;
  diagnostics: string[];
}

export interface VariantBenchmarkResult {
  label: string;
  success: boolean;
  error?: string | null;
  iterations: number;
  runs_ms: number[];
  mean_ms?: number | null;
  median_ms?: number | null;
  min_ms?: number | null;
  max_ms?: number | null;
  stddev_ms?: number | null;
  peak_memory_kb?: number | null;
}

export interface BenchmarkResponse {
  language: string;
  compiler_version: string;
  compiler_flags: string;
  environment: Record<string, string>;
  is_sample_data: boolean;
  original: VariantBenchmarkResult;
  optimized?: VariantBenchmarkResult | null;
  speedup_factor?: number | null;
  notes: string[];
}

export interface GPUAnalysisResponse {
  analysis_mode: "static_only" | "toolchain_enabled";
  gpu_available: boolean;
  cuda_toolchain_available: boolean;
  toolchain_status: Record<string, ToolAvailability>;
  kernels: {
    name: string;
    qualifier: string;
    line: number;
    uses_shared_memory: boolean;
    uses_syncthreads: boolean;
    has_bounds_check: boolean;
  }[];
  launch_configurations: string[];
  findings: {
    category: string;
    severity: "info" | "warning" | "high";
    line: number;
    title: string;
    detail: string;
    recommendation: string;
  }[];
  recommendations: string[];
  honest_status_note: string;
}

export interface HistoryItem {
  id: number;
  kind: string;
  language: string;
  title: string;
  status: string;
  summary: string;
  metrics: Record<string, unknown>;
  created_at: string;
}

export interface LLMProviderInfo {
  id: string;
  name: string;
  configured: boolean;
  default_model: string;
  available_models: string[];
}

export interface LLMSettingsResponse {
  active_provider: string;
  active_model: string;
  providers: LLMProviderInfo[];
}

export interface LLMTestResponse {
  provider: string;
  model: string;
  ok: boolean;
  latency_ms: number;
  detail: string;
}
