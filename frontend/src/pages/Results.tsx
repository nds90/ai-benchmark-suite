import { useApi } from '../hooks/useApi';
import { getBenchmarkRuns } from '../services/api';
import { Link } from 'react-router-dom';
import { Trophy, Eye, Clock, Activity } from 'lucide-react';

export default function Results() {
  const { data: runs } = useApi(() => getBenchmarkRuns({ limit: '50' }), []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Results</h1>
        <p className="text-dark-400 mt-1">Browse all benchmark runs and view detailed scoring</p>
      </div>

      {runs && runs.length > 0 ? (
        <div className="card overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-dark-700">
                <th className="text-left py-3 px-4 text-dark-400 font-medium">Name</th>
                <th className="text-left py-3 px-4 text-dark-400 font-medium">Modality</th>
                <th className="text-left py-3 px-4 text-dark-400 font-medium">Status</th>
                <th className="text-left py-3 px-4 text-dark-400 font-medium">Score</th>
                <th className="text-left py-3 px-4 text-dark-400 font-medium">Grade</th>
                <th className="text-left py-3 px-4 text-dark-400 font-medium">Rec. Score</th>
                <th className="text-left py-3 px-4 text-dark-400 font-medium">Progress</th>
                <th className="text-left py-3 px-4 text-dark-400 font-medium">Date</th>
                <th className="text-left py-3 px-4 text-dark-400 font-medium"></th>
              </tr>
            </thead>
            <tbody>
              {runs.map(run => (
                <tr key={run.id} className="border-b border-dark-800 hover:bg-dark-800/50">
                  <td className="py-3 px-4 font-medium">{run.name}</td>
                  <td className="py-3 px-4">
                    <span className={`badge-${run.modality === 'llm' ? 'blue' : run.modality === 'vision' ? 'purple' : run.modality === 'coding' ? 'green' : run.modality === 'image_gen' ? 'yellow' : 'red'}`}>
                      {run.modality.replace('_', ' ')}
                    </span>
                  </td>
                  <td className="py-3 px-4">
                    <span className={`badge-${run.status === 'completed' ? 'green' : run.status === 'running' ? 'blue' : run.status === 'failed' ? 'red' : 'yellow'}`}>
                      {run.status}
                    </span>
                  </td>
                  <td className="py-3 px-4 font-mono">{run.overall_score?.toFixed(1) ?? '—'}</td>
                  <td className="py-3 px-4">
                    {run.metric_summary?.grade ? (
                      <span className={`text-lg font-bold grade-${run.metric_summary.grade}`}>{run.metric_summary.grade}</span>
                    ) : '—'}
                  </td>
                  <td className="py-3 px-4 font-mono">{run.recommendation_score?.toFixed(1) ?? '—'}</td>
                  <td className="py-3 px-4">
                    <div className="w-20 bg-dark-700 rounded-full h-2">
                      <div className="bg-accent-blue h-2 rounded-full" style={{ width: `${run.progress}%` }} />
                    </div>
                  </td>
                  <td className="py-3 px-4 text-dark-400 text-xs">
                    {run.created_at ? new Date(run.created_at).toLocaleDateString() : '—'}
                  </td>
                  <td className="py-3 px-4">
                    {run.status === 'completed' && (
                      <Link to={`/results/${run.id}`} className="text-accent-blue hover:text-blue-300 flex items-center gap-1 text-xs">
                        <Eye size={14} /> Details
                      </Link>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="text-center py-16 text-dark-500">
          <Activity size={48} className="mx-auto mb-4 opacity-50" />
          <p className="text-lg">No benchmark results yet</p>
          <Link to="/run" className="btn-primary mt-4 inline-block">Run a Benchmark</Link>
        </div>
      )}
    </div>
  );
}
