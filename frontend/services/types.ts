export interface User {
  id: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  expires_in_minutes: number;
  user: User;
}

export type Row = Record<string, any>;

export interface PresentationRow {
  code_module: string;
  code_presentation: string;
  enrollments: number;
  mean_score: number | null;
  mean_early_clicks: number;
  withdrawal_rate: number;
  high_risk: number;
}

export interface Overview {
  totals: {
    enrollments: number;
    unique_students: number;
    modules: number;
    presentations: number;
  };
  students_requiring_attention: number;
  risk_distribution: Record<string, number>;
  success_distribution: Record<string, number>;
  average_academic_performance: number | null;
  average_early_engagement_clicks: number | null;
  average_active_days: number | null;
  historical_withdrawal_rate: number | null;
  note: string;
  by_presentation: PresentationRow[];
  performance_trend: { code_presentation: string; enrollments: number; mean_score: number | null; withdrawal_rate: number }[];
  courses: Row[];
}

export interface StudentsPage {
  items: Row[];
  page: number;
  page_size: number;
  total: number;
  pages: number;
  filters: {
    modules: string[];
    presentations: string[];
    risk_bands: string[];
  };
}

export interface StudentDetail {
  student_id: number;
  enrollments: Row[];
  performance: Row[];
  engagement: Row[];
  dropout_indicators: Row[];
}

export interface RiskPrediction {
  enrollment_id: string;
  student_id: number;
  module: string;
  presentation: string;
  probability_withdrawn: number;
  risk_band: string;
  decision_threshold: number;
  prediction: string;
  model_version: string;
  model_type: string;
  cutoff_day: number;
  source: string;
  caveat: string;
  top_factors?: { feature: string; value: number | null; shap_value: number; direction: string }[];
}

export interface RiskResponse {
  student_id: number;
  ml_predictions: RiskPrediction[];
  ml_available: boolean;
  rule_based_indicators: Row[];
  historical_note: string;
}

export interface Citation {
  title: string;
  source: string;
  category?: string;
  score?: number;
}

export interface AgentResponse {
  thread_id: string;
  status: string;
  intent?: string | null;
  final_answer?: string | null;
  agent_outputs: Record<string, Row>;
  citations: Citation[];
  errors: string[];
  requires_human_review: boolean;
  pending_action?: Row | null;
  approval?: Row | null;
  llm_provider?: string | null;
  session_id?: string | null;
}

export interface CaseItem {
  id: string;
  student_id: number;
  module: string;
  presentation: string;
  risk_score: number;
  risk_band: string;
  priority: string;
  status: string;
  summary: string;
  evidence: Row;
  recommendation: string;
  communication_draft: string;
  decision: string | null;
  decision_notes: string | null;
  reviewed_by: string | null;
  reviewed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface ReportItem {
  id: string;
  title: string;
  report_type: string;
  format: string;
  status: string;
  summary: string;
  parameters: Row;
  created_at: string;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  agent_outputs?: Record<string, unknown>;
  pending_action?: Row | null;
}
