import { useState, useEffect } from 'react';
import { useApi } from '../hooks/useApi';
import { getModels, getDatasets, createBenchmarkRun, getBenchmarkRun } from '../services/api';
import { PlayCircle, Loader2, CheckCircle2, XCircle } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import type { AIModel, Dataset, BenchmarkRun } from '../types';

export default function RunBenchmark() {
  const navigate = useNavigate();
  const { data: models } = useApi(() => getModels(), []);
  const { data: datasets } = useApi(() => getDatasets(), []);

  const [name, setName] = useState('');
  const [modelId, setModelId] = useState<number>(0);
  const [datasetId, setDatasetId] = useState<number>(0);
  const [config, setConfig] = useState({
    concurrency: 1,
    num_runs: 1,
    warmup_iterations: 2,
    max_retries: 3,
    max_tokens: 512,
    temperature: 0.0,
    timeout: 60,
  });
  const [running, setRunning] = useState(false);
  const [activeRun, setActiveRun] = useState<BenchmarkRun | null>(null);

  const selectedModel = models?.find(m => m.id === modelId);
  const filteredDatasets = datasets?.filter(d => !selectedModel || d.target_modality === selectedModel.model_type);

  const handleRun = async () => {
    if (!name || !modelId || !datasetId) return;
    setRunning(true);
    try {
      const run = await createBenchmarkRun({ name, model_id: modelId, dataset_id: datasetId, config });
      setActiveRun(run);
    } catch (err) {
      alert('Failed to start benchmark');
      setRunning(false);
    }
  };

  // Poll active run
  useEffect(() => {
    if (!activeRun || activeRun.status === 'completed' || activeRun.status === 'failed') {
      if (activeRun?.status === 'completed') {
        setRunning(false);
      }
      return;
    }

    const interval = setInterval(async () => {
      try {
        const updated = await getBenchmarkRun(activeRun.id);
        setActiveRun(updated);
        if (updated.status === 'completed' || updated.status === 'failed') {
          clearInterval(interval);
          setRunning(false);
        }
      } catch {
        clearInterval(interval);
        setRunning(false);
      }
    }, 2000);

    return () => clearInterval(interval);
  }, [activeRun]);

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-3xl font-bold">Run Benchmark</h1>
        <p className="text-dark-400 mt-1">Configure and launch a benchmark evaluation</p>
      </div>

      <div className="card space-y-6">
        <div>
          <label className="text-sm text-dark-400 font-medium">Benchmark Name *</label>
          <input className="input-field mt-2" value={name} onChange={e => setName(e.target.value)} placeholder="GPT-4o on MMLU — Full Evaluation" />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div>
            <label className="text-sm text-dark-400 font-medium">Model *</label>
            <select className="select-field mt-2" value={modelId} onChange={e => setModelId(Number(e.target.value))}>
              <option value={0}>Select a model...</option>
              {models?.map(m => (
                <option key={m.id} value={m.id}>{m.name} ({m.provider} · {m.model_type})</option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-sm text-dark-400 font-medium">Dataset *</label>
            <select className="select-field mt-2" value={datasetId} onChange={e => setDatasetId(Number(e.target.value))}>
              <option value={0}>Select a dataset...</option>
              {filteredDatasets?.map(d => (
                <option key={d.id} value={d.id}>{d.name} ({d.sample_count} samples)</option>
              ))}
            </select>
          </div>
        </div>

        {/* Config */}
        <div>
          <h3 className="text-sm font-medium text-dark-300 mb-3">Benchmark Configuration</h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div>
              <label className="text-xs text-dark-400">Concurrency</label>
              <input type="number" className="input-field mt-1" value={config.concurrency} min={1} max={20}
                onChange={e => setConfig({ ...config, concurrency: Number(e.target.value) })} />
              <p className="text-xs text-dark-500 mt-1">Parallel requests</p>
            </div>
            <div>
              <label className="text-xs text-dark-400">Number of Runs</label>
              <input type="number" className="input-field mt-1" value={config.num_runs} min={1} max={10}
                onChange={e => setConfig({ ...config, num_runs: Number(e.target.value) })} />
              <p className="text-xs text-dark-500 mt-1">For averaging</p>
            </div>
            <div>
              <label className="text-xs text-dark-400">Warmup</label>
              <input type="number" className="input-field mt-1" value={config.warmup_iterations} min={0} max={10}
                onChange={e => setConfig({ ...config, warmup_iterations: Number(e.target.value) })} />
              <p className="text-xs text-dark-500 mt-1">Warmup samples</p>
            </div>
            <div>
              <label className="text-xs text-dark-400">Max Retries</label>
              <input type="number" className="input-field mt-1" value={config.max_retries} min={0} max={10}
                onChange={e => setConfig({ ...config, max_retries: Number(e.target.value) })} />
              <p className="text-xs text-dark-500 mt-1">Retry on failure</p>
            </div>
            <div>
              <label className="text-xs text-dark-400">Max Tokens</label>
              <input type="number" className="input-field mt-1" value={config.max_tokens} min={1} max={8192}
                onChange={e => setConfig({ ...config, max_tokens: Number(e.target.value) })} />
            </div>
            <div>
              <label className="text-xs text-dark-400">Temperature</label>
              <input type="number" className="input-field mt-1" value={config.temperature} min={0} max={2} step={0.1}
                onChange={e => setConfig({ ...config, temperature: Number(e.target.value) })} />
            </div>
            <div>
              <label className="text-xs text-dark-400">Timeout (s)</label>
              <input type="number" className="input-field mt-1" value={config.timeout} min={5} max={600}
                onChange={e => setConfig({ ...config, timeout: Number(e.target.value) })} />
            </div>
          </div>
        </div>

        <button
          onClick={handleRun}
          disabled={running || !name || !modelId || !datasetId}
          className="btn-primary flex items-center gap-2 w-full justify-center py-3 text-lg"
        >
          {running ? <Loader2 size={20} className="animate-spin" /> : <PlayCircle size={20} />}
          {running ? 'Benchmark Running...' : 'Start Benchmark'}
        </button>
      </div>

      {/* Progress */}
      {activeRun && (
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-semibold flex items-center gap-2">
              {activeRun.status === 'completed' ? <CheckCircle2 size={20} className="text-green-400" /> :
               activeRun.status === 'failed' ? <XCircle size={20} className="text-red-400" /> :
               <Loader2 size={20} className="text-accent-blue animate-spin" />}
              {activeRun.name}
            </h3>
            <span className={`badge-${activeRun.status === 'completed' ? 'green' : activeRun.status === 'failed' ? 'red' : 'blue'}`}>
              {activeRun.status}
            </span>
          </div>

          <div className="mb-3">
            <div className="flex justify-between text-sm text-dark-400 mb-1">
              <span>Progress</span>
              <span>{activeRun.progress.toFixed(1)}%</span>
            </div>
            <div className="w-full bg-dark-700 rounded-full h-3">
              <div
                className={`h-3 rounded-full transition-all duration-500 ${activeRun.status === 'completed' ? 'bg-green-500' : activeRun.status === 'failed' ? 'bg-red-500' : 'bg-accent-blue'}`}
                style={{ width: `${activeRun.progress}%` }}
              />
            </div>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
            <div className="bg-dark-900 rounded-lg p-3">
              <p className="text-dark-400">Processed</p>
              <p className="font-mono">{activeRun.processed_samples}/{activeRun.total_samples}</p>
            </div>
            <div className="bg-dark-900 rounded-lg p-3">
              <p className="text-dark-400">Score</p>
              <p className="font-mono">{activeRun.overall_score?.toFixed(1) ?? '—'}/100</p>
            </div>
            <div className="bg-dark-900 rounded-lg p-3">
              <p className="text-dark-400">Grade</p>
              <p className={`font-bold grade-${activeRun.metric_summary?.grade || 'F'}`}>
                {activeRun.metric_summary?.grade || '—'}
              </p>
            </div>
            <div className="bg-dark-900 rounded-lg p-3">
              <p className="text-dark-400">Rec. Score</p>
              <p className="font-mono">{activeRun.recommendation_score?.toFixed(1) ?? '—'}/100</p>
            </div>
          </div>

          {activeRun.status === 'completed' && (
            <div className="mt-4 flex gap-3">
              <button onClick={() => navigate(`/results/${activeRun.id}`)} className="btn-primary">View Full Results & Scoring</button>
              <button onClick={() => navigate('/leaderboard')} className="btn-secondary">View Leaderboard</button>
            </div>
          )}

          {activeRun.error_message && (
            <div className="mt-4 p-3 bg-red-500/10 border border-red-500/20 rounded-lg text-sm text-red-400">
              {activeRun.error_message}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
