import axios from 'axios';
import type {
  AIModel, Dataset, DatasetSample, BenchmarkRun, BenchmarkResult,
  LeaderboardEntry, MetricsCatalogEntry, HardwareInfo, ScoringResult,
} from '../types';

const api = axios.create({ baseURL: '/api' });

// Models
export const getModels = (params?: Record<string, string>) =>
  api.get<AIModel[]>('/models/', { params }).then(r => r.data);
export const getModel = (id: number) =>
  api.get<AIModel>(`/models/${id}`).then(r => r.data);
export const createModel = (data: Partial<AIModel> & { api_key?: string }) =>
  api.post<AIModel>('/models/', data).then(r => r.data);
export const updateModel = (id: number, data: Partial<AIModel> & { api_key?: string }) =>
  api.put<AIModel>(`/models/${id}`, data).then(r => r.data);
export const deleteModel = (id: number) =>
  api.delete(`/models/${id}`);

// Datasets
export const getDatasets = (params?: Record<string, string>) =>
  api.get<Dataset[]>('/datasets/', { params }).then(r => r.data);
export const getBuiltinDatasets = () =>
  api.get<Record<string, string>[]>('/datasets/builtin').then(r => r.data);
export const getDataset = (id: number) =>
  api.get<Dataset>(`/datasets/${id}`).then(r => r.data);
export const createDataset = (data: Partial<Dataset>) =>
  api.post<Dataset>('/datasets/', data).then(r => r.data);
export const deleteDataset = (id: number) =>
  api.delete(`/datasets/${id}`);
export const getSamples = (datasetId: number, limit = 100, offset = 0) =>
  api.get<DatasetSample[]>(`/datasets/${datasetId}/samples`, { params: { limit, offset } }).then(r => r.data);
export const addSample = (datasetId: number, data: Partial<DatasetSample>) =>
  api.post<DatasetSample>(`/datasets/${datasetId}/samples`, data).then(r => r.data);
export const uploadSamples = (datasetId: number, file: File) => {
  const form = new FormData();
  form.append('file', file);
  return api.post(`/datasets/${datasetId}/upload`, form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  }).then(r => r.data);
};

// Benchmarks
export const getBenchmarkRuns = (params?: Record<string, string>) =>
  api.get<BenchmarkRun[]>('/benchmarks/', { params }).then(r => r.data);
export const getBenchmarkRun = (id: number) =>
  api.get<BenchmarkRun>(`/benchmarks/${id}`).then(r => r.data);
export const getBenchmarkResults = (runId: number, limit = 100) =>
  api.get<BenchmarkResult[]>(`/benchmarks/${runId}/results`, { params: { limit } }).then(r => r.data);
export const createBenchmarkRun = (data: { name: string; model_id: number; dataset_id: number; config?: Record<string, unknown> }) =>
  api.post<BenchmarkRun>('/benchmarks/', data).then(r => r.data);
export const cancelBenchmarkRun = (id: number) =>
  api.post<BenchmarkRun>(`/benchmarks/${id}/cancel`).then(r => r.data);

// Results & Leaderboard
export const getLeaderboard = (modality?: string) =>
  api.get<LeaderboardEntry[]>('/results/leaderboard', { params: modality ? { modality } : {} }).then(r => r.data);
export const compareModels = (modelIds: number[], modality?: string) =>
  api.get('/results/compare', { params: { model_ids: modelIds.join(','), ...(modality ? { modality } : {}) } }).then(r => r.data);
export const getRunScoring = (runId: number) =>
  api.get<ScoringResult>(`/results/${runId}/scoring`).then(r => r.data);
export const exportResults = (runId: number, format: 'json' | 'csv') =>
  api.get(`/results/${runId}/export/${format}`, { responseType: 'blob' }).then(r => r.data);

// Metrics Catalog
export const getMetricsCatalog = (modality?: string) =>
  api.get<MetricsCatalogEntry[]>('/results/metrics/catalog', { params: modality ? { modality } : {} }).then(r => r.data);

// Hardware
export const detectHardware = () =>
  api.get<HardwareInfo>('/hardware/detect').then(r => r.data);

// Health
export const healthCheck = () =>
  api.get('/health').then(r => r.data);
