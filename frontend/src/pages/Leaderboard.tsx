import { useState } from 'react';
import { useApi } from '../hooks/useApi';
import { getLeaderboard } from '../services/api';
import { Trophy, Medal, Crown } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { Link } from 'react-router-dom';

const MODALITIES = ['all', 'llm', 'vision', 'coding', 'image_gen', 'video_gen'];

const medals = ['🥇', '🥈', '🥉'];

export default function Leaderboard() {
  const [modality, setModality] = useState('all');
  const { data: entries } = useApi(
    () => getLeaderboard(modality === 'all' ? undefined : modality),
    [modality]
  );

  const chartData = entries?.slice(0, 10).map(e => ({
    name: e.model_name.length > 20 ? e.model_name.slice(0, 20) + '…' : e.model_name,
    overall: e.overall_score,
    recommendation: e.recommendation_score,
  })) || [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Leaderboard</h1>
        <p className="text-dark-400 mt-1">Rank models by benchmark performance across modalities</p>
      </div>

      {/* Modality Filter */}
      <div className="flex gap-2 flex-wrap">
        {MODALITIES.map(m => (
          <button
            key={m}
            onClick={() => setModality(m)}
            className={`btn-secondary text-sm ${modality === m ? '!bg-accent-blue !text-white !border-accent-blue' : ''}`}
          >
            {m === 'all' ? 'All Modalities' : m.replace('_', ' ')}
          </button>
        ))}
      </div>

      {/* Chart */}
      {chartData.length > 0 && (
        <div className="card">
          <h2 className="text-lg font-semibold mb-4">Score Comparison</h2>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis dataKey="name" tick={{ fill: '#94a3b8', fontSize: 11 }} />
              <YAxis tick={{ fill: '#94a3b8', fontSize: 12 }} domain={[0, 100]} />
              <Tooltip contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px' }} />
              <Bar dataKey="overall" fill="#3b82f6" name="Overall Score" radius={[4, 4, 0, 0]} />
              <Bar dataKey="recommendation" fill="#8b5cf6" name="Recommendation Score" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Leaderboard Table */}
      <div className="card">
        {entries && entries.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-dark-700">
                  <th className="text-left py-3 px-4 text-dark-400 font-medium w-12">#</th>
                  <th className="text-left py-3 px-4 text-dark-400 font-medium">Model</th>
                  <th className="text-left py-3 px-4 text-dark-400 font-medium">Provider</th>
                  <th className="text-left py-3 px-4 text-dark-400 font-medium">Modality</th>
                  <th className="text-left py-3 px-4 text-dark-400 font-medium">Score</th>
                  <th className="text-left py-3 px-4 text-dark-400 font-medium">Grade</th>
                  <th className="text-left py-3 px-4 text-dark-400 font-medium">Rec. Score</th>
                  <th className="text-left py-3 px-4 text-dark-400 font-medium">Categories</th>
                  <th className="text-left py-3 px-4 text-dark-400 font-medium"></th>
                </tr>
              </thead>
              <tbody>
                {entries.map((entry, idx) => (
                  <tr key={`${entry.model_id}-${entry.modality}`} className="border-b border-dark-800 hover:bg-dark-800/50">
                    <td className="py-3 px-4">
                      {idx < 3 ? (
                        <span className="text-xl">{medals[idx]}</span>
                      ) : (
                        <span className="text-dark-400 font-mono">{idx + 1}</span>
                      )}
                    </td>
                    <td className="py-3 px-4 font-medium">{entry.model_name}</td>
                    <td className="py-3 px-4 text-dark-400 capitalize">{entry.provider}</td>
                    <td className="py-3 px-4">
                      <span className={`badge-${entry.modality === 'llm' ? 'blue' : entry.modality === 'vision' ? 'purple' : entry.modality === 'coding' ? 'green' : 'yellow'}`}>
                        {entry.modality.replace('_', ' ')}
                      </span>
                    </td>
                    <td className="py-3 px-4 font-mono font-bold">{entry.overall_score.toFixed(1)}</td>
                    <td className="py-3 px-4">
                      <span className={`text-lg font-bold grade-${entry.grade}`}>{entry.grade}</span>
                    </td>
                    <td className="py-3 px-4 font-mono text-accent-purple">{entry.recommendation_score.toFixed(1)}</td>
                    <td className="py-3 px-4">
                      <div className="flex gap-1 flex-wrap">
                        {Object.entries(entry.category_scores).map(([cat, score]) => (
                          <span key={cat} className="text-xs bg-dark-700 px-1.5 py-0.5 rounded" title={`${cat}: ${score}`}>
                            {cat.slice(0, 3)}: {score.toFixed(0)}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td className="py-3 px-4">
                      <Link to={`/results/${entry.run_id}`} className="text-accent-blue hover:text-blue-300 text-xs">
                        Details →
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="text-center py-16 text-dark-500">
            <Trophy size={48} className="mx-auto mb-4 opacity-50" />
            <p className="text-lg">No leaderboard entries yet</p>
            <p className="text-sm mt-1">Complete a benchmark run to see results here</p>
          </div>
        )}
      </div>
    </div>
  );
}
