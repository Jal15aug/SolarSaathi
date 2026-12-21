export interface ExplanationLayer {
  what_recommended: string;
  why_recommended: string;
  inputs_used: Record<string, unknown>;
  assumptions: string[];
  limitations: string[];
}

export interface ReadinessCheck {
  key: string;
  label: string;
  required: boolean;
  status: "available" | "warning" | "unavailable";
  detail: string;
}

export interface ReadinessResponse {
  ready: boolean;
  status: "ready" | "ready_offline_ai" | "unavailable";
  llm_provider: "cloud_llm" | "offline";
  guest_mode_enabled?: boolean;
  admin_auth_configured: boolean;
  checks: ReadinessCheck[];
}

export interface OverviewData {
  last_updated_utc?: string;
  kpis: {
    total_consumers: number;
    labeled_consumers: number;
    total_records: number;
    labeled_gen_mwh: number;
    labeled_exp_mwh: number;
    selected_model: string;
    model_version: string;
    feature_count: number;
    cv_wape_pct: number;
    cv_mae: number;
    val_wape_pct: number;
    val_mae: number;
    val_r2: number;
    static_baseline_val_wape_pct: number | null;
    official_floor_wape_pct: number;
    retrained_on_full_labeled: boolean;
    zero_gen_pct?: number;
  };
  monthly_trends: Array<{
    pstng_month: string;
    gen_mwh: number;
    exp_mwh: number;
    imp_mwh: number;
    active_bills: number;
    total_bills: number;
  }>;
  generation_distribution?: Array<{
    range_kwh: string;
    bills: number;
  }>;
  submission_status: {
    file: string;
    rows: number;
    empty_dates: number;
    min_kwh: number;
    mean_kwh: number;
    max_kwh: number;
  } | null;
  v1_comparison?: {
    v1_cv_wape_pct: number;
    v1_val_wape_pct: number;
    v1_val_mae: number;
    v1_val_r2: number;
  };
  insights: Array<{
    title: string;
    detail: string;
    badge: string;
  }>;
}

export interface AdvisorResult {
  ok: boolean;
  policy_status?: "verified_policy" | "illustrative_fallback" | "unavailable";
  policy_warnings?: string[];
  policy_sources?: Array<{
    policy_key: string;
    title: string;
    version: number;
    effective_from: string;
    effective_until?: string | null;
    last_verified: string;
    source_url: string;
  }>;
  bill_breakdown?: {
    basis: string;
    complete_bill_available: boolean;
    energy_charge_before_inr: number;
    energy_charge_after_inr: number;
    fixed_charge_per_kw_inr: number | null;
    sanctioned_load_kw: number | null;
    fixed_charge_before_inr: number | null;
    fixed_charge_after_inr: number | null;
    electricity_duty_note: string;
    rebates_note: string;
    total_bill_with_fixed_before_inr: number | null;
    total_bill_with_fixed_after_inr: number | null;
    savings_basis: string;
  };
  inputs: Record<string, number | string | null>;
  outputs: {
    est_monthly_gen_kwh: number;
    est_yearly_gen_kwh: number;
    bill_before_inr: number;
    bill_after_inr: number;
    offset_kwh_per_month: number;
    excess_kwh_per_month: number;
    bill_coverage_pct: number;
    recommended_capacity_kw: number;
    est_monthly_savings_inr: number;
    est_yearly_savings_inr: number;
    gross_system_cost_inr: number;
    central_subsidy_inr: number;
    net_system_cost_inr: number;
    payback_years: number | null;
    annual_co2_tonnes: number;
    lifetime_co2_tonnes: number;
    equiv_trees_per_year: number;
    lifetime_savings_25y_inr: number;
    lifetime_net_profit_25y_inr: number;
    monthly_emi_inr: number;
    net_monthly_during_loan_inr: number;
  };
  rooftop_analysis: {
    available_sqft: number;
    required_sqft_for_proposed: number;
    roof_max_kw: number;
    usage_recommended_kw: number;
    effective_recommended_kw: number;
    roof_constrained: boolean;
    sqft_per_kw_assumption: number;
  };
  slab_comparison: Array<{
    slab: string;
    rate_inr: number;
    before_units: number;
    after_units: number;
    before_inr: number;
    after_inr: number;
  }>;
  monthly_profile: Array<{
    month: string;
    est_generation_kwh: number;
    consumption_kwh: number;
  }>;
  cashflow_25y: Array<{
    year: number;
    annual_savings_inr: number;
    cumulative_savings_inr: number;
    net_cost_inr: number;
    net_position_inr: number;
  }>;
  scenarios: Array<{
    "Capacity (kW)": number;
    "Est. Gen (kWh/mo)": number;
    "Usage Offset (%)": number;
    "Monthly Savings (₹)": number;
    "Central CFA (₹)": number;
    "Net Cost (₹)": number;
    "Payback (yrs)": number | null;
    "CO₂ Saved (t/yr)": number;
  }>;
  subsidy_info: {
    scheme: string;
    status?: string;
    source: string;
    eligible: boolean;
    slabs: Array<{ capacity: string; cfa_inr: number }>;
    state_topup_note: string;
    loan_note?: string;
  };
  assumptions: string[];
  explanation: ExplanationLayer;
}

export interface ModelMetricsResponse {
  version: string;
  selected_model: string;
  selection_criterion: string;
  retrained_on_full_labeled: boolean;
  feature_count: number;
  trained_at_utc: string;
  blend_weights?: Record<string, number>;
  v1_comparison?: {
    v1_cv_wape_pct: number;
    v1_val_wape_pct: number;
    v1_val_mae: number;
    v1_val_r2: number;
  };
  v2_comparison?: {
    v2_cv_wape_pct: number;
    v2_val_wape_pct: number;
    v2_val_mae: number;
    v2_val_r2: number;
  };
  time_holdout_sep2026?: {
    split: string;
    test_rows: number;
    wape_pct: number;
    mae_kwh: number;
    rmse_kwh: number;
    r2: number;
  };
  interval_coverage?: {
    nominal_pct: number;
    overall_val_pct: number;
    active_val_pct: number;
  };
  error_concentration?: {
    all_val_consumers: number;
    all_val_wape_pct: number;
    all_val_mae_kwh: number;
    top_5_rows_share_pct: number;
    top_10_rows_share_pct: number;
    top_3_consumers_share_pct: number;
    top_5_consumers_share_pct: number;
    clean_consumers: number;
    clean_rows: number;
    clean_wape_pct: number;
    clean_mae_kwh: number;
    normal_active_rows: number;
    normal_active_wape_pct: number;
    normal_active_mae_kwh: number;
    anomaly_accounts_excluded_in_clean_slice: number;
  };
  official_wape_floor?: {
    wape_pct: number;
    note: string;
    train_dup_floor_pct?: number;
    val_dup_floor_pct?: number;
  };
  data_summary: Record<string, number>;
  models: Array<{
    name: string;
    kind: string;
    cv_metrics: { wape_pct: number; mae: number; rmse: number; r2: number };
    val_metrics: { wape_pct: number; mae: number; rmse: number; r2: number };
  }>;
  top_features: Array<{ feature: string; importance: number }>;
}

export interface ValidationPayload {
  model_key: string;
  model_label: string;
  available_models: Array<{ key: string; label: string }>;
  wape_pct: number;
  mae_kwh: number;
  total_rows: number;
  scatter: Array<{ actual: number; predicted: number; export_gt0: boolean; circle: string; month: string }>;
  residual_hist: Array<{ bin_center: number; count: number }>;
  regime_breakdown: Array<{ regime: string; rows: number; mae_kwh: number; total_abs_error_kwh: number }>;
  monthly_actual_vs_pred: Array<{ pstng_month: string; actual_mwh: number; pred_mwh: number }>;
}

export interface DatasetOverview {
  dataset_name: string;
  train_rows: number;
  val_rows: number;
  test_rows: number;
  total_rows: number;
  train_consumers: number;
  val_consumers: number;
  test_consumers: number;
  total_consumers: number;
  raw_columns: number;
  engineered_features: number;
  target_column: string;
  prediction_column: string;
  date_min: string | null;
  date_max: string | null;
  train_exact_dups: number;
  test_empty_dates: number;
  test_distinct_keys: number;
  zero_target_pct: number;
  validation_status: string;
  schema: Array<{
    column: string;
    dtype: string;
    missing_count: number;
    missing_pct: number;
    in_test: boolean;
    role: string;
    description: string;
  }>;
}

export interface KnowledgeItem {
  id: string;
  title: string;
  category: string;
  summary: string;
  details: string[];
  source_name: string;
  source_url: string;
  last_verified: string;
  publisher?: string;
  doc_type?: string;
  verification_status?: string;
  tags: string[];
}

export interface CopilotSession {
  session_id: string;
  title: string;
  message_count: number;
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  id?: number;
  role: "user" | "assistant";
  content: string;
  mode?: string;
  provider?: string;
  citations?: Array<{ title: string; source_name: string; source_url: string; last_verified: string }>;
  tools_used?: string[];
  tool_outputs?: Record<string, any>;
}
