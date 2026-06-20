import { useParams, Link } from 'react-router-dom';
import { useApi } from '../hooks/useApi';
import { getRunScoring, exportResults } from '../services/api';
import { ArrowLeft, Download, Trophy, AlertTriangle, Info } from 'lucide-react';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
} from 'recharts';
import { useState } from 'react';

export default function ResultDetail() {
  const { runId } = useParams<{ runId: string }>();
  const { data: scoring, loading } = useApi(() => getRunScoring(Number(runId)), [runId]);
  const [expandedMetric, setExpandedMetric] = useState<string | null>(null);

  const handleExport = async (format: 'json' | 'csv') => {
    const blob = await exportResults(Number(runId), format);
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `benchmark_${runId}.${format}`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (loading) {
    return <div className="flex items-center justify-center py-20 text-dark-400">Loading results...</div>;
  }

  if (!scoring) {
    return <div className="text-center py-20 text-dark-500">Run not found</div>;
  }

  const categoryData = Object.entries(scoring.category_scores).map(([name, score]) => ({
    name: name.charAt(0).toUpperCase() + name.slice(1),
    score,
    fullMark: 100,
  }));

  const metricByCategory: Record<string, typeof scoring.metric_details> = {};
  scoring.metric_details.forEach(m => {
    if (!metricByCategory[m.category]) metricByCategory[m.category] = [];
    metricByCategory[m.category].push(m);
  });

  const ratingColors: Record<string, string> = {
    Excellent: 'text-green-400 bg-green-500/10',
    Good: 'text-blue-400 bg-blue-500/10',
    Acceptable: 'text-yellow-400 bg-yellow-500/10',
    'Below Average': 'text-orange-400 bg-orange-500/10',
    Poor: 'text-red-400 bg-red-500/10',
  };

  return (
    <div className="space-y-8">
      <div className="flex items-center gap-4">
        <Link to="/results" className="text-dark-400 hover:text-dark-200"><ArrowLeft size={20} /></Link>
        <div className="flex-1">
          <h1 className="text-3xl font-bold">Benchmark Results</h1>
          <p className="text-dark-400 mt-1">{scoring.model_name} · {scoring.modality.toUpperCase()}</p>
        </div>
        <div className="flex gap-2">
          <button onClick={() => handleExport('json')} className="btn-secondary flex items-center gap-1 text-sm">
            <Download size={14} /> JSON
          </button>
          <button onClick={() => handleExport('csv')} className="btn-secondary flex items-center gap-1 text-sm">
            <Download size={14} /> CSV
          </button>
        </div>
      </div>

      {/* Score Summary */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="card text-center">
          <p className="text-xs text-dark-400 uppercase tracking-wider mb-2">Overall Score</p>
          <p className={`text-4xl font-bold grade-${scoring.grade}`}>{scoring.overall_score.toFixed(1)}</p>
          <p className="text-sm text-dark-400 mt-1">/ 100</p>
        </div>
        <div className="card text-center">
          <p className="text-xs text-dark-400 uppercase tracking-wider mb-2">Grade</p>
          <p className={`text-5xl font-bold grade-${scoring.grade}`}>{scoring.grade}</p>
        </div>
        <div className="card text-center">
          <p className="text-xs text-dark-400 uppercase tracking-wider mb-2">Recommendation Score</p>
          <p className="text-4xl font-bold text-accent-purple">{scoring.recommendation_score.toFixed(1)}</p>
          <p className="text-sm text-dark-400 mt-1">/ 100</p>
        </div>
        <div className="card text-center">
          <p className="text-xs text-dark-400 uppercase tracking-wider mb-2">Category Scores</p>
          <div className="space-y-1 mt-2">
            {Object.entries(scoring.category_scores).map(([cat, score]) => (
              <div key={cat} className="flex justify-between text-sm">
                <span className="text-dark-400 capitalize">{cat}</span>
                <span className="font-mono">{score.toFixed(1)}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Recommendation */}
      <div className="card border-l-4 border-l-accent-purple">
        <h2 className="text-lg font-semibold mb-3 flex items-center gap-2">
          <Trophy size={20} className="text-accent-purple" /> AI Recommendation
        </h2>
        <div className="prose prose-invert prose-sm max-w-none">
          {scoring.recommendation.split('\n').map((line, i) => (
            <p key={i} className={`${line.startsWith('**') ? 'font-semibold' : ''} ${line.includes('✅') ? 'text-green-400' : ''} ${line.includes('⚠️') ? 'text-yellow-400' : ''} ${line.includes('🏆') ? 'text-green-300' : ''} ${line.includes('❌') ? 'text-red-400' : ''} ${line.includes('🔶') ? 'text-yellow-400' : ''}`}>
              {line.replace(/\*\*/g, '')}
            </p>
          ))}
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card">
          <h3 className="font-semibold mb-4">Category Radar</h3>
          <ResponsiveContainer width="100%" height={300}>
            <RadarChart data={categoryData}>
              <PolarGrid stroke="#334155" />
              <PolarAngleAxis dataKey="name" tick={{ fill: '#94a3b8', fontSize: 12 }} />
              <PolarRadiusAxis domain={[0, 100]} tick={{ fill: '#64748b', fontSize: 10 }} />
              <Radar name="Score" dataKey="score" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.2} />
            </RadarChart>
          </ResponsiveContainer>
        </div>
        <div className="card">
          <h3 className="font-semibold mb-4">Category Scores</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={categoryData} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis type="number" domain={[0, 100]} tick={{ fill: '#94a3b8', fontSize: 12 }} />
              <YAxis type="category" dataKey="name" tick={{ fill: '#94a3b8', fontSize: 12 }} width={80} />
              <Tooltip contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px' }} />
              <Bar dataKey="score" radius={[0, 4, 4, 0]}>
                {categoryData.map((entry, index) => {
                  const color = entry.score >= 80 ? '#10b981' : entry.score >= 60 ? '#3b82f6' : entry.score >= 40 ? '#f59e0b' : '#ef4444';
                  return <rect key={index} fill={color} />;
                })}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Metric Details with Why It Matters */}
      <div className="card">
        <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
          <Info size={20} className="text-accent-cyan" /> Detailed Metrics & Why They Matter
        </h2>

        {Object.entries(metricByCategory).map(([category, metrics]) => (
          <div key={category} className="mb-6">
            <h3 className="text-sm font-medium text-dark-300 uppercase tracking-wider mb-3 capitalize border-b border-dark-700 pb-2">
              {category}
            </h3>
            <div className="space-y-2">
              {metrics.map(metric => (
                <div key={metric.metric_key} className="bg-dark-900 rounded-lg overflow-hidden">
                  <button
                    onClick={() => setExpandedMetric(expandedMetric === metric.metric_key ? null : metric.metric_key)}
                    className="w-full flex items-center justify-between p-4 hover:bg-dark-800 transition-colors text-left"
                  >
                    <div className="flex items-center gap-3 flex-1">
                      <span className={`text-xs font-bold px-2 py-1 rounded ${ratingColors[metric.rating] || 'bg-dark-700'}`}>
                        {metric.rating}
                      </span>
                      <div>
                        <p className="font-medium text-sm">{metric.metric_name}</p>
                        <p className="text-xs text-dark-500">{metric.description}</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-4">
                      <div className="text-right">
                        <p className="font-mono text-sm">{metric.value} <span className="text-dark-500">{metric.unit}</span></p>
                        <p className="text-xs text-dark-400">Score: {metric.score.toFixed(1)}/100</p>
                      </div>
                      <div className="w-16 bg-dark-700 rounded-full h-2">
                        <div
                          className={`h-2 rounded-full ${metric.score >= 80 ? 'bg-green-500' : metric.score >= 60 ? 'bg-blue-500' : metric.score >= 40 ? 'bg-yellow-500' : 'bg-red-500'}`}
                          style={{ width: `${metric.score}%` }}
                        />
                      </div>
                    </div>
                  </button>

                  {expandedMetric === metric.metric_key && (
                    <div className="px-4 pb-4 border-t border-dark-800">
                      <div className="mt-3 p-3 bg-dark-800 rounded-lg">
                        <p className="text-xs text-accent-cyan font-medium uppercase tracking-wider mb-1">Why This Matters</p>
                        <p className="text-sm text-dark-300">{metric.why_it_matters}</p>
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>

      {/* Resource Snapshot */}
      {scoring.resource_snapshot && (
        <div className="card">
          <h2 className="text-lg font-semibold mb-4">Resource Usage During Benchmark</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="bg-dark-900 rounded-lg p-4">
              <p className="text-xs text-dark-400">CPU Usage</p>
              <p className="text-xl font-mono">{scoring.resource_snapshot.cpu_percent.toFixed(1)}%</p>
            </div>
            <div className="bg-dark-900 rounded-lg p-4">
              <p className="text-xs text-dark-400">RAM Used</p>
              <p className="text-xl font-mono">{scoring.resource_snapshot.ram_used_gb.toFixed(1)} / {scoring.resource_snapshot.ram_total_gb.toFixed(1)} GB</p>
            </div>
            <div className="bg-dark-900 rounded-lg p-4">
              <p className="text-xs text-dark-400">RAM Usage</p>
              <p className="text-xl font-mono">{scoring.resource_snapshot.ram_percent.toFixed(1)}%</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
