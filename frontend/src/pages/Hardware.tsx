import { useApi } from '../hooks/useApi';
import { detectHardware } from '../services/api';
import { Cpu, HardDrive, MemoryStick, Monitor } from 'lucide-react';

export default function Hardware() {
  const { data: hw, loading, refetch } = useApi(() => detectHardware(), []);

  if (loading) return <div className="text-dark-400 py-10 text-center">Detecting hardware...</div>;
  if (!hw) return <div className="text-dark-500 py-10 text-center">Failed to detect hardware</div>;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Hardware Profile</h1>
          <p className="text-dark-400 mt-1">Detected system hardware — benchmark results are tagged with this profile</p>
        </div>
        <button onClick={refetch} className="btn-secondary">Re-detect</button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="card">
          <div className="flex items-center gap-3 mb-4">
            <div className="p-3 bg-dark-700 rounded-lg"><Cpu size={24} className="text-accent-blue" /></div>
            <div>
              <h2 className="text-lg font-semibold">CPU</h2>
              <p className="text-sm text-dark-400">Processor</p>
            </div>
          </div>
          <div className="space-y-3">
            <div className="flex justify-between bg-dark-900 rounded-lg p-3">
              <span className="text-dark-400">Model</span>
              <span className="font-medium">{hw.cpu.model}</span>
            </div>
            <div className="flex justify-between bg-dark-900 rounded-lg p-3">
              <span className="text-dark-400">Cores</span>
              <span className="font-mono">{hw.cpu.cores}</span>
            </div>
            <div className="flex justify-between bg-dark-900 rounded-lg p-3">
              <span className="text-dark-400">Threads</span>
              <span className="font-mono">{hw.cpu.threads}</span>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center gap-3 mb-4">
            <div className="p-3 bg-dark-700 rounded-lg"><Monitor size={24} className="text-accent-purple" /></div>
            <div>
              <h2 className="text-lg font-semibold">GPU</h2>
              <p className="text-sm text-dark-400">Graphics Processor</p>
            </div>
          </div>
          <div className="space-y-3">
            <div className="flex justify-between bg-dark-900 rounded-lg p-3">
              <span className="text-dark-400">Model</span>
              <span className="font-medium">{hw.gpu.model}</span>
            </div>
            <div className="flex justify-between bg-dark-900 rounded-lg p-3">
              <span className="text-dark-400">VRAM</span>
              <span className="font-mono">{hw.gpu.vram_gb} GB</span>
            </div>
            <div className="flex justify-between bg-dark-900 rounded-lg p-3">
              <span className="text-dark-400">Count</span>
              <span className="font-mono">{hw.gpu.count}</span>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center gap-3 mb-4">
            <div className="p-3 bg-dark-700 rounded-lg"><MemoryStick size={24} className="text-accent-green" /></div>
            <div>
              <h2 className="text-lg font-semibold">Memory</h2>
              <p className="text-sm text-dark-400">System RAM</p>
            </div>
          </div>
          <div className="space-y-3">
            <div className="flex justify-between bg-dark-900 rounded-lg p-3">
              <span className="text-dark-400">Total</span>
              <span className="font-mono">{hw.ram.total_gb} GB</span>
            </div>
            <div className="flex justify-between bg-dark-900 rounded-lg p-3">
              <span className="text-dark-400">Available</span>
              <span className="font-mono">{hw.ram.available_gb} GB</span>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center gap-3 mb-4">
            <div className="p-3 bg-dark-700 rounded-lg"><HardDrive size={24} className="text-accent-yellow" /></div>
            <div>
              <h2 className="text-lg font-semibold">System</h2>
              <p className="text-sm text-dark-400">OS & Runtime</p>
            </div>
          </div>
          <div className="space-y-3">
            <div className="flex justify-between bg-dark-900 rounded-lg p-3">
              <span className="text-dark-400">OS</span>
              <span className="font-medium">{hw.os}</span>
            </div>
            <div className="flex justify-between bg-dark-900 rounded-lg p-3">
              <span className="text-dark-400">Python</span>
              <span className="font-mono">{hw.python_version}</span>
            </div>
          </div>
        </div>
      </div>

      <div className="card">
        <h2 className="text-lg font-semibold mb-3">Why Hardware Profiling Matters</h2>
        <p className="text-sm text-dark-400 leading-relaxed">
          Hardware profiling automatically tags each benchmark run with system specs. This enables comparing the same model
          across different hardware configurations — revealing how GPU, RAM, and CPU affect throughput and latency.
          It also helps determine the minimum hardware requirements for acceptable performance in production.
        </p>
      </div>
    </div>
  );
}
