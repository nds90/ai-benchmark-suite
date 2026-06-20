import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import Models from './pages/Models';
import Datasets from './pages/Datasets';
import RunBenchmark from './pages/RunBenchmark';
import Results from './pages/Results';
import ResultDetail from './pages/ResultDetail';
import Leaderboard from './pages/Leaderboard';
import Hardware from './pages/Hardware';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route path="/" element={<Dashboard />} />
          <Route path="/models" element={<Models />} />
          <Route path="/datasets" element={<Datasets />} />
          <Route path="/run" element={<RunBenchmark />} />
          <Route path="/results" element={<Results />} />
          <Route path="/results/:runId" element={<ResultDetail />} />
          <Route path="/leaderboard" element={<Leaderboard />} />
          <Route path="/hardware" element={<Hardware />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
