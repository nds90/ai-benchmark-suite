import { useState } from 'react';
import { useApi } from '../hooks/useApi';
import { getModels, createModel, deleteModel } from '../services/api';
import { Plus, Trash2, Brain, ExternalLink } from 'lucide-react';
import type { AIModel } from '../types';

const PROVIDERS = ['openai', 'anthropic', 'google', 'meta', 'huggingface', 'mistral', 'cohere', 'replicate', 'stability', 'local', 'custom'];
const MODEL_TYPES = ['llm', 'vision', 'coding', 'image_gen', 'video_gen'];

const typeColors: Record<string, string> = {
  llm: 'badge-blue', vision: 'badge-purple', coding: 'badge-green',
  image_gen: 'badge-yellow', video_gen: 'badge-red',
};

export default function Models() {
  const { data: models, refetch } = useApi(() => getModels(), []);
  const [showForm, setShowForm] = useState(false);
  const [filter, setFilter] = useState('');
  const [form, setForm] = useState({
    name: '', provider: 'openai', model_type: 'llm',
    api_endpoint: '', api_key: '', version: '',
    parameters_count: '', description: '',
  });

  const handleCreate = async () => {
    try {
      await createModel(form);
      setShowForm(false);
      setForm({ name: '', provider: 'openai', model_type: 'llm', api_endpoint: '', api_key: '', version: '', parameters_count: '', description: '' });
      refetch();
    } catch (err) {
      alert('Failed to create model');
    }
  };

  const handleDelete = async (id: number) => {
    if (confirm('Delete this model?')) {
      await deleteModel(id);
      refetch();
    }
  };

  const filtered = models?.filter(m =>
    !filter || m.model_type === filter || m.provider === filter
  ) || [];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Models</h1>
          <p className="text-dark-400 mt-1">Register and manage AI models for benchmarking</p>
        </div>
        <button onClick={() => setShowForm(!showForm)} className="btn-primary flex items-center gap-2">
          <Plus size={18} /> Add Model
        </button>
      </div>

      {/* Filter */}
      <div className="flex gap-2 flex-wrap">
        <button onClick={() => setFilter('')} className={`btn-secondary text-sm ${!filter ? '!bg-accent-blue !text-white !border-accent-blue' : ''}`}>All</button>
        {MODEL_TYPES.map(t => (
          <button key={t} onClick={() => setFilter(t)} className={`btn-secondary text-sm ${filter === t ? '!bg-accent-blue !text-white !border-accent-blue' : ''}`}>
            {t.replace('_', ' ')}
          </button>
        ))}
      </div>

      {/* Create Form */}
      {showForm && (
        <div className="card space-y-4">
          <h2 className="text-lg font-semibold">Register New Model</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="text-sm text-dark-400">Name *</label>
              <input className="input-field mt-1" value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} placeholder="GPT-4o, Claude 3.5, etc." />
            </div>
            <div>
              <label className="text-sm text-dark-400">Provider</label>
              <select className="select-field mt-1" value={form.provider} onChange={e => setForm({ ...form, provider: e.target.value })}>
                {PROVIDERS.map(p => <option key={p} value={p}>{p}</option>)}
              </select>
            </div>
            <div>
              <label className="text-sm text-dark-400">Model Type</label>
              <select className="select-field mt-1" value={form.model_type} onChange={e => setForm({ ...form, model_type: e.target.value })}>
                {MODEL_TYPES.map(t => <option key={t} value={t}>{t.replace('_', ' ')}</option>)}
              </select>
            </div>
            <div>
              <label className="text-sm text-dark-400">API Endpoint</label>
              <input className="input-field mt-1" value={form.api_endpoint} onChange={e => setForm({ ...form, api_endpoint: e.target.value })} placeholder="https://api.openai.com/v1/chat/completions" />
            </div>
            <div>
              <label className="text-sm text-dark-400">API Key</label>
              <input className="input-field mt-1" type="password" value={form.api_key} onChange={e => setForm({ ...form, api_key: e.target.value })} placeholder="sk-..." />
            </div>
            <div>
              <label className="text-sm text-dark-400">Version</label>
              <input className="input-field mt-1" value={form.version} onChange={e => setForm({ ...form, version: e.target.value })} placeholder="gpt-4o-2024-08-06" />
            </div>
            <div>
              <label className="text-sm text-dark-400">Parameters Count</label>
              <input className="input-field mt-1" value={form.parameters_count} onChange={e => setForm({ ...form, parameters_count: e.target.value })} placeholder="175B" />
            </div>
            <div>
              <label className="text-sm text-dark-400">Description</label>
              <input className="input-field mt-1" value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} />
            </div>
          </div>
          <div className="flex gap-3">
            <button onClick={handleCreate} className="btn-primary">Create Model</button>
            <button onClick={() => setShowForm(false)} className="btn-secondary">Cancel</button>
          </div>
        </div>
      )}

      {/* Models List */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {filtered.map((model: AIModel) => (
          <div key={model.id} className="card hover:border-dark-500 transition-colors">
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-dark-700 rounded-lg">
                  <Brain size={20} className="text-accent-blue" />
                </div>
                <div>
                  <h3 className="font-semibold">{model.name}</h3>
                  <p className="text-xs text-dark-400">{model.provider} · {model.version || 'N/A'}</p>
                </div>
              </div>
              <button onClick={() => handleDelete(model.id)} className="text-dark-500 hover:text-red-400 transition-colors">
                <Trash2 size={16} />
              </button>
            </div>
            <div className="mt-4 flex flex-wrap gap-2">
              <span className={typeColors[model.model_type] || 'badge-blue'}>{model.model_type.replace('_', ' ')}</span>
              {model.parameters_count && <span className="badge bg-dark-700 text-dark-300">{model.parameters_count}</span>}
            </div>
            {model.description && (
              <p className="text-sm text-dark-400 mt-3 line-clamp-2">{model.description}</p>
            )}
            {model.api_endpoint && (
              <div className="mt-3 flex items-center gap-1 text-xs text-dark-500">
                <ExternalLink size={12} />
                <span className="truncate">{model.api_endpoint}</span>
              </div>
            )}
          </div>
        ))}
      </div>

      {filtered.length === 0 && (
        <div className="text-center py-16 text-dark-500">
          <Brain size={48} className="mx-auto mb-4 opacity-50" />
          <p className="text-lg">No models registered</p>
          <p className="text-sm mt-1">Add your first AI model to start benchmarking</p>
        </div>
      )}
    </div>
  );
}
