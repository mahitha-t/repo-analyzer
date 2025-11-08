import { useState } from "react";
import axios from "axios";
import ResultCard from "../components/ResultCard";

export default function Home() {
  const [repoUrl, setRepoUrl] = useState("");
  const [analysisId, setAnalysisId] = useState<string | null>(null);
  const [status, setStatus] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<Array<any>>([]);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [isQuerying, setIsQuerying] = useState(false);

  function formatSimilarity(score: number) {
    // Convert L2 distance to a simple similarity percent: 1 / (1 + d)
    const sim = 1 / (1 + score);
    return Math.round(sim * 100);
  }

  async function handleAnalyze(e: React.FormEvent) {
    e.preventDefault();
    setStatus("cloning & analyzing...");
    setIsAnalyzing(true);
    try {
      const resp = await axios.post("http://localhost:8000/analyze", { repo_url: repoUrl, max_files: 50 }, { headers: { 'Content-Type': 'application/json' } });
      setAnalysisId(resp.data.analysis_id);
      setStatus(`analysis_id: ${resp.data.analysis_id}`);
    } catch (err: any) {
      console.error('Full error:', err);
      setStatus(`error: ${err?.response?.data?.detail || err.message || 'Unknown error'}`);
    } finally {
      setIsAnalyzing(false);
    }
  }

  async function handleQuery(e: React.FormEvent) {
    e.preventDefault();
    if (!analysisId) return setStatus("no analysis_id set");
    setStatus("querying...");
    setIsQuerying(true);
    try {
      const resp = await axios.post("http://localhost:8000/query", { analysis_id: analysisId, query, top_k: 8 });
      // Attach similarity percent to results for easier display
      const withSim = (resp.data.results || []).map((r: any) => ({ ...r, similarity: formatSimilarity(r.score) }));
      setResults(withSim);
      setStatus(`found ${withSim.length} results`);
    } catch (err: any) {
      console.error('Full error:', err);
      setStatus(`error: ${err?.response?.data?.detail || err.message || 'Unknown error'}`);
    } finally {
      setIsQuerying(false);
    }
  }

  return (
    <div className="app-root">
      <header className="topbar">
        <h1>Repo Analyzer</h1>
        <p className="subtitle">Transformer-powered code search & insights</p>
      </header>

      <main className="container">
        <section className="card">
          <form className="row" onSubmit={handleAnalyze}>
            <input className="input" value={repoUrl} onChange={(e) => setRepoUrl(e.target.value)} placeholder="https://github.com/owner/repo.git" />
            <button className="btn primary" type="submit" disabled={isAnalyzing}>{isAnalyzing ? 'Analyzing...' : 'Analyze'}</button>
          </form>
          <div className="muted">{status || 'Paste a repository URL and click Analyze.'}</div>
        </section>

        <section className="card">
          <form className="row" onSubmit={handleQuery}>
            <input className="input" value={analysisId ?? ""} onChange={(e) => setAnalysisId(e.target.value)} placeholder="analysis_id (auto-filled)" />
            <input className="input" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search query — e.g. 'convert snake_case to camelCase'" />
            <button className="btn" type="submit" disabled={isQuerying}>{isQuerying ? 'Searching...' : 'Query'}</button>
          </form>
        </section>

        <section className="card results">
          <h2>Results</h2>
          {results.length === 0 ? (
            <div className="muted">No results yet — run a query to see matching files.</div>
          ) : (
            <div className="results-grid">
              {results.map((r, i) => (
                <ResultCard key={i} path={r.path} score={r.score} similarity={r.similarity} />
              ))}
            </div>
          )}
        </section>
      </main>

      <footer className="footer">Built with Hugging Face • LangChain • FAISS • Next.js</footer>
    </div>
  );
}
