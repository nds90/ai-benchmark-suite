import { NavLink, Outlet } from 'react-router-dom';
import { BarChart3, Brain, Database, PlayCircle, Trophy, Settings, Cpu } from 'lucide-react';

const navItems = [
  { to: '/', icon: BarChart3, label: 'Dashboard' },
  { to: '/models', icon: Brain, label: 'Models' },
  { to: '/datasets', icon: Database, label: 'Datasets' },
  { to: '/run', icon: PlayCircle, label: 'Run Benchmark' },
  { to: '/results', icon: Trophy, label: 'Results' },
  { to: '/leaderboard', icon: Trophy, label: 'Leaderboard' },
  { to: '/hardware', icon: Cpu, label: 'Hardware' },
];

export default function Layout() {
  return (
    <div className="flex h-screen overflow-hidden">
      <aside className="w-64 bg-dark-900 border-r border-dark-700 flex flex-col">
        <div className="p-6 border-b border-dark-700">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-accent-blue to-accent-purple flex items-center justify-center">
              <BarChart3 size={22} className="text-white" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-white">AI Benchmark</h1>
              <p className="text-xs text-dark-400">Suite v1.0</p>
            </div>
          </div>
        </div>

        <nav className="flex-1 p-4 space-y-1">
          {navItems.map(({ to, icon: Icon, label }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-accent-blue/10 text-accent-blue'
                    : 'text-dark-400 hover:text-dark-200 hover:bg-dark-800'
                }`
              }
            >
              <Icon size={18} />
              {label}
            </NavLink>
          ))}
        </nav>

        <div className="p-4 border-t border-dark-700">
          <div className="card !p-3 bg-dark-800/50">
            <p className="text-xs text-dark-400">Professional AI benchmarking</p>
            <p className="text-xs text-dark-500 mt-1">LLM · Vision · Code · Image · Video</p>
          </div>
        </div>
      </aside>

      <main className="flex-1 overflow-y-auto">
        <div className="p-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
