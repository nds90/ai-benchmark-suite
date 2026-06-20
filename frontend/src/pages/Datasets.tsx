import { useState } from 'react';
import { useApi } from '../hooks/useApi';
import { getDatasets, createDataset, deleteDataset, getBuiltinDatasets, uploadSamples } from '../services/api';
import { Plus, Trash2, Database, Upload, FileText } from 'lucide-react';
import type { Dataset } from '../types';

export default function Datasets() {
  const { data: datasets, refetch } = useApi(() => getDatasets(), []);
  const [showForm, setShowForm] = useState(false);
  const [showUpload, setShowUpload] = useState<number | null>(null);
  const [form, setForm] = useState({ name: '', dataset_type: 'custom', description: '', target_modality: 'llm' });

  const handleCreate = async () => {
    await createDataset(form);
    setShowForm(false);
    setForm({ name: '', dataset_type: 'custom', description: '', target_modality: 'llm' });
    refetch();
  };

  const handleDelete = async (id: number) => {
    if (confirm('Delete this dataset?')) {
      await deleteDataset(id);
      refetch();
    }
  };

  const handleUpload = async (datasetId: number, file: File) => {
    try {
      await uploadSamples(datasetId, file);
      setShowUpload(null);
      refetch();
    } catch {
      alert('Upload failed');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Datasets</h1>
          <p className="text-dark-400 mt-1">Manage benchmark datasets — built-in standards and custom data</p>
        </div>
        <button onClick={() => setShowForm(!showForm)} className="btn-primary flex items-center gap-2">
          <Plus size={18} /> New Dataset
        </button>
      </div>

      {showForm && (
        <div className="card space-y-4">
          <h2 className="text-lg font-semibold">Create Dataset</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="text-sm text-dark-400">Name *</label>
              <input className="input-field mt-1" value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} />
            </div>
            <div>
              <label className="text-sm text-dark-400">Target Modality</label>
              <select className="select-field mt-1" value={form.target_modality} onChange={e => setForm({ ...form, target_modality: e.target.value })}>
                <option value="llm">LLM</option>
                <option value="vision">Vision</option>
                <option value="coding">Coding</option>
                <option value="image_gen">Image Gen</option>
                <option value="video_gen">Video Gen</option>
              </select>
            </div>
            <div className="md:col-span-2">
              <label className="text-sm text-dark-400">Description</label>
              <textarea className="input-field mt-1" rows={2} value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} />
            </div>
          </div>
          <div className="flex gap-3">
            <button onClick={handleCreate} className="btn-primary">Create</button>
            <button onClick={() => setShowForm(false)} className="btn-secondary">Cancel</button>
          </div>
        </div>
      )}

      {/* Built-in Datasets Info */}
      <div className="card">
        <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
          <Database size={20} className="text-accent-purple" /> Built-in Benchmark Datasets
        </h2>
        <p className="text-sm text-dark-400 mb-4">These standard benchmarks are automatically available for evaluation:</p>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {[
            { name: 'MMLU', desc: '57-subject language understanding', modality: 'LLM' },
            { name: 'HumanEval', desc: '164 Python coding problems', modality: 'Coding' },
            { name: 'GSM8K', desc: 'Grade school math reasoning', modality: 'LLM' },
            { name: 'TruthfulQA', desc: 'Hallucination & truthfulness', modality: 'LLM' },
            { name: 'MBPP', desc: '974 basic Python problems', modality: 'Coding' },
            { name: 'BigCodeBench', desc: 'Real-world coding tasks', modality: 'Coding' },
            { name: 'IFEval', desc: 'Instruction following', modality: 'LLM' },
            { name: 'COCO', desc: 'Object detection subset', modality: 'Vision' },
            { name: 'Image Gen Prompts', desc: 'Text-to-image evaluation', modality: 'Image Gen' },
            { name: 'Video Gen Prompts', desc: 'Text-to-video evaluation', modality: 'Video Gen' },
          ].map(ds => (
            <div key={ds.name} className="flex items-center gap-3 bg-dark-900 rounded-lg p-3">
              <FileText size={16} className="text-accent-blue flex-shrink-0" />
              <div>
                <p className="text-sm font-medium">{ds.name}</p>
                <p className="text-xs text-dark-400">{ds.desc} · <span className="text-accent-blue">{ds.modality}</span></p>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Custom Datasets */}
      <div className="card">
        <h2 className="text-lg font-semibold mb-4">Custom Datasets</h2>
        {datasets && datasets.length > 0 ? (
          <div className="space-y-3">
            {datasets.map((ds: Dataset) => (
              <div key={ds.id} className="flex items-center justify-between bg-dark-900 rounded-lg p-4">
                <div className="flex items-center gap-3">
                  <Database size={18} className={ds.is_builtin ? 'text-accent-purple' : 'text-accent-green'} />
                  <div>
                    <p className="font-medium">{ds.name}</p>
                    <p className="text-xs text-dark-400">
                      {ds.dataset_type} · {ds.target_modality} · {ds.sample_count} samples
                      {ds.is_builtin ? ' · Built-in' : ''}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <button onClick={() => setShowUpload(showUpload === ds.id ? null : ds.id)} className="btn-secondary text-sm flex items-center gap-1">
                    <Upload size={14} /> Upload
                  </button>
                  {!ds.is_builtin && (
                    <button onClick={() => handleDelete(ds.id)} className="text-dark-500 hover:text-red-400">
                      <Trash2 size={16} />
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-dark-500 text-center py-8">No datasets yet</p>
        )}
      </div>

      {/* Upload Modal */}
      {showUpload !== null && (
        <div className="card">
          <h3 className="font-semibold mb-3">Upload Samples (JSON, JSONL, CSV)</h3>
          <input type="file" accept=".json,.jsonl,.csv" onChange={e => {
            const file = e.target.files?.[0];
            if (file) handleUpload(showUpload, file);
          }} className="text-sm text-dark-400" />
          <p className="text-xs text-dark-500 mt-2">
            JSON: array of objects with "input"/"expected" keys. CSV: columns "input", "expected". JSONL: one JSON object per line.
          </p>
          <button onClick={() => setShowUpload(null)} className="btn-secondary text-sm mt-3">Cancel</button>
        </div>
      )}
    </div>
  );
}
