export interface AIModel {
  id: number;
  name: string;
  provider: string;
  model_type: string;
  api_endpoint?: string;
  version?: string;
  parameters_count?: string;
  description?: string;
  tags?: string[];
  config?: Record<string, unknown>;
  created_at?: string;
  updated_at?: string;
}

export interface Dataset {
  id: number;
  name: string;
  dataset_type: string;
  description?: string;
  target_modality?: string;
  sample_count: number;
  is_builtin: number;
  config?: Record<string, unknown>;
  created_at?: string;
}

export interface DatasetSample {
  id: number;
  dataset_id: number;
  input_data?: string;
  expected_output?: string;
  metadata?: Record<string, unknown>;
  difficulty?: number;
}

export interface BenchmarkRun {
  id: number;
  name: string;
  model_id: number;
  dataset_id: number;
  modality: string;
  status: string;
  config?: Record<string, unknown>;
  progress: number;
  started_at?: string;
  completed_at?: string;
  error_message?: string;
  total_samples: number;
  processed_samples: number;
  overall_score?: number;
  recommendation_score?: number;
  recommendation?: string;
  metric_summary?: MetricSummary;
  created_at?: string;
}

export interface MetricSummary {
  metrics: Record<string, number>;
  category_scores: Record<string, number>;
  metric_details: MetricDetail[];
  grade: string;
  resource_snapshot?: ResourceSnapshot;
}

export interface MetricDetail {
  metric_key: string;
  metric_name: string;
  value: number;
  unit: string;
  score: number;
  category: string;
  description: string;
  why_it_matters: string;
  rating: string;
}

export interface ResourceSnapshot {
  cpu_percent: number;
  ram_used_gb: number;
  ram_total_gb: number;
  ram_percent: number;
}

export interface BenchmarkResult {
  id: number;
  run_id: number;
  sample_id?: number;
  input_data?: string;
  expected_output?: string;
  actual_output?: string;
  latency_ms?: number;
  tokens_generated?: number;
  tokens_per_second?: number;
  time_to_first_token_ms?: number;
  success: boolean;
  error?: string;
  metadata?: Record<string, unknown>;
}

export interface LeaderboardEntry {
  model_id: number;
  model_name: string;
  provider: string;
  modality: string;
  overall_score: number;
  recommendation_score: number;
  grade: string;
  category_scores: Record<string, number>;
  recommendation: string;
  run_id: number;
  completed_at?: string;
}

export interface MetricsCatalogEntry {
  key: string;
  name: string;
  description: string;
  why_it_matters: string;
  unit: string;
  category: string;
  modality: string;
}

export interface HardwareInfo {
  cpu: { model: string; cores: number; threads: number };
  ram: { total_gb: number; available_gb: number };
  gpu: { model: string; vram_gb: number; count: number };
  os: string;
  python_version: string;
}

export interface ScoringResult {
  run_id: number;
  model_name: string;
  modality: string;
  overall_score: number;
  recommendation_score: number;
  recommendation: string;
  grade: string;
  category_scores: Record<string, number>;
  metrics: Record<string, number>;
  metric_details: MetricDetail[];
  resource_snapshot: ResourceSnapshot;
}
