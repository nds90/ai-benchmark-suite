import { useApi } from '../hooks/useApi';
import { getBenchmarkRuns, detectHardware, getLeaderboard } from '../services/api';
import { Activity, Brain, Cpu, Trophy, Zap, AlertTriangle } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import { Link } from 'react-router-dom';

const COLORS = ['#3b82f6', '#8b5cf6', '#10b981', '#f59e0b', '#ef4444', '#06b6d4'];

export default function Dashboard() {
  const { data: runs } = useApi(() => getBenchmarkRuns({ limit: '10' }), []);
  const { data: hardware } = useApi(() => detectHardware(), []);
  const { data: leaderboard } = useApi(() => getLeaderboard(), []);

  const totalRuns = runs?.length || 0;
  const completedRuns = runs?.filter(r => r.status === 'completed').length || 0;
  const runningRuns = runs?.filter(r => r.status === 'running').length || 0;
  const failedRuns = runs?.filter(r => r.status === 'failed').length || 0;

  const modalityCounts: Record<string, number> = {};
  runs?.forEach(r => {
    modalityCounts[r.modality] = (modalityCounts[r.modality] || 0) + 1;
  });
  const modalityData = Object.entries(modalityCounts).map(([name, value]) => ({ name, value }));

  const scoreData = leaderboard?.slice(0, 8).map(e => ({
    name: e.model_name.length > 15 ? e.model_name.slice(0, 15) + '…' : e.model_name,
    score: e.overall_score,
  })) || [];

  const stats = [
    { label: 'Total Runs', value: totalRuns, icon: Activity, color: 'text-accent-blue' },
    { label: 'Completed', value: completedRuns, icon: Trophy, color: 'text-accent-green' },
    { label: 'Running', value: runningRuns, icon: Zap, color: 'text-accent-yellow' },
    { label: 'Failed', value: failedRuns, icon: AlertTriangle, color: 'text-accent-red' },
  ];

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold">Dashboard</h1>
        <p className="text-dark-400 mt-1">Overview of your AI model benchmarking activity</p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map(({ label, value, icon: Icon, color }) => (
          <div key={label} className="card flex items-center gap-4">
            <div className={`p-3 rounded-lg bg-dark-700 ${color}`}>
              <Icon size={24} />
            </div>
            <div>
              <p className="text-2xl font-bold">{value}</p>
              <p className="text-sm text-dark-400">{label}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Hardware Info */}
      {hardware && (
        <div className="card">
          <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
            <Cpu size={20} className="text-accent-purple" /> System Hardware
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="bg-dark-900 rounded-lg p-4">
              <p className="text-xs text-dark-400 uppercase tracking-wider">CPU</p>
              <p className="font-medium mt-1">{hardware.cpu.model}</p>
              <p className="text-sm text-dark-400">{hardware.cpu.cores} cores / {hardware.cpu.threads} threads</p>
            </div>
            <div className="bg-dark-900 rounded-lg p-4">
              <p className="text-xs text-dark-400 uppercase tracking-wider">GPU</p>
              <p className="font-medium mt-1">{hardware.gpu.model}</p>
              <p className="text-sm text-dark-400">{hardware.gpu.vram_gb} GB VRAM × {hardware.gpu.count}</p>
            </div>
            <div className="bg-dark-900 rounded-lg p-4">
              <p className="text-xs text-dark-400 uppercase tracking-wider">Memory</p>
              <p className="font-medium mt-1">{hardware.ram.total_gb} GB DDR</p>
              <p className="text-sm text-dark-400">{hardware.os}</p>
            </div>
          </div>
        </div>
      )}

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Score Chart */}
        <div className="card">
          <h2 className="text-lg font-semibold mb-4">Top Model Scores</h2>
          {scoreData.length > 0 ? (
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={scoreData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                <XAxis dataKey="name" tick={{ fill: '#94a3b8', fontSize: 12 }} />
                <YAxis tick={{ fill: '#94a3b8', fontSize: 12 }} domain={[0, 100]} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px' }}
                  labelStyle={{ color: '#e2e8f0' }}
                />
                <Bar dataKey="score" fill="#3b82f6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-[250px] text-dark-500">
              <p>No benchmark results yet. <Link to="/run" className="text-accent-blue hover:underline">Run a benchmark →</Link></p>
            </div>
          )}
        </div>

        {/* Modality Distribution */}
        <div className="card">
          <h2 className="text-lg font-semibold mb-4">Benchmark Distribution</h2>
          {modalityData.length > 0 ? (
            <ResponsiveContainer width="100%" height={250}>
              <PieChart>
                <Pie data={modalityData} cx="50%" cy="50%" innerRadius={60} outerRadius={100} paddingAngle={4} dataKey="value" label={({ name, value }) => `${name}: ${value}`}>
                  {modalityData.map((_, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px' }} />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-[250px] text-dark-500">
              <p>No benchmark runs yet.</p>
            </div>
          )}
        </div>
      </div>

      {/* Recent Runs */}
      <div className="card">
        <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
          <Activity size={20} className="text-accent-cyan" /> Recent Benchmark Runs
        </h2>
        {runs && runs.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-dark-700">
                  <th className="text-left py-3 px-4 text-dark-400 font-medium">Name</th>
                  <th className="text-left py-3 px-4 text-dark-400 font-medium">Modality</th>
                  <th className="text-left py-3 px-4 text-dark-400 font-medium">Status</th>
                  <th className="text-left py-3 px-4 text-dark-400 font-medium">Progress</th>
                  <th className="text-left py-3 px-4 text-dark-400 font-medium">Score</th>
                  <th className="text-left py-3 px-4 text-dark-400 font-medium">Grade</th>
                </tr>
              </thead>
              <tbody>
                {runs.map(run => (
                  <tr key={run.id} className="border-b border-dark-800 hover:bg-dark-800/50">
                    <td className="py-3 px-4 font-medium">{run.name}</td>
                    <td className="py-3 px-4">
                      <span className={`badge-${run.modality === 'llm' ? 'blue' : run.modality === 'vision' ? 'purple' : run.modality === 'coding' ? 'green' : 'yellow'}`}>
                        {run.modality}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <span className={`badge-${run.status === 'completed' ? 'green' : run.status === 'running' ? 'blue' : run.status === 'failed' ? 'red' : 'yellow'}`}>
                        {run.status}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <div className="w-24 bg-dark-700 rounded-full h-2">
                        <div className="bg-accent-blue h-2 rounded-full transition-all" style={{ width: `${run.progress}%` }} />
                      </div>
                    </td>
                    <td className="py-3 px-4 font-mono">{run.overall_score?.toFixed(1) ?? '—'}</td>
                    <td className="py-3 px-4">
                      {run.metric_summary?.grade ? (
                        <span className={`text-lg font-bold grade-${run.metric_summary.grade}`}>{run.metric_summary.grade}</span>
                      ) : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="text-center py-12 text-dark-500">
            <Brain size={48} className="mx-auto mb-4 opacity-50" />
            <p className="text-lg">No benchmark runs yet</p>
            <Link to="/run" className="btn-primary mt-4 inline-block">Run Your First Benchmark</Link>
          </div>
        )}
      </div>
    </div>
  );
}
