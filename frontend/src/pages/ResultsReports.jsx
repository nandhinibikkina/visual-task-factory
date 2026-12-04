import React, { useEffect, useState } from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';
import { Download, RefreshCw, CheckCircle2, XCircle, TrendingUp, AlertCircle } from 'lucide-react';
import { api, assetUrl } from '../api/client';
import { StatusBadge, formatLabel } from '../components/StatusBadge';

export default function ResultsReports({ notify }) {
  const [data, setData] = useState({ summary: null, results: [] });
  const [stats, setStats] = useState(null);
  const [category, setCategory] = useState('all');
  const [modelName, setModelName] = useState('');
  const [loading, setLoading] = useState(true);

  const loadAll = async () => {
    setLoading(true);
    try {
      const [res, dash] = await Promise.all([
        api.getEvaluationResults({ category, model_name: modelName || undefined }),
        api.getDashboardStats(),
      ]);
      setData(res);
      setStats(dash);
    } catch (err) {
      notify('error', `Failed to load evaluation reports: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, [category, modelName]);

  const summary = data.summary || {};
  const results = data.results || [];
  const uniqueModels = Array.from(new Set((stats?.model_comparison || []).map((m) => m.model_name)));

  const catChart = Object.entries(summary.category_accuracy || {}).map(([k, v]) => ({
    name: formatLabel(k),
    accuracy: v,
  }));
  const diffChart = Object.entries(summary.difficulty_accuracy || {}).map(([k, v]) => ({
    name: formatLabel(k),
    accuracy: v,
  }));
  const reasonChart = Object.entries(summary.reasoning_accuracy || {}).map(([k, v]) => ({
    name: formatLabel(k),
    accuracy: v,
  }));

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 18, flexWrap: 'wrap', gap: 12 }}>
        <div>
          <h2 style={{ margin: 0, fontSize: '1.35rem' }}>Analytics, Results &amp; Reports</h2>
          <p style={{ margin: '4px 0 0', color: 'var(--text-muted)', fontSize: '0.88rem' }}>
            Inspect model strengths &amp; weaknesses, compare accuracy across dimensions, and export CSV/PDF reports.
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          <button type="button" className="btn btn-secondary btn-sm" onClick={loadAll}>
            <RefreshCw size={15} /> Refresh
          </button>
          <a href={api.exportReportUrl('csv', { category, model_name: modelName })} className="btn btn-secondary btn-sm">
            <Download size={15} /> Export CSV
          </a>
          <a href={api.exportReportUrl('pdf', { category, model_name: modelName })} className="btn btn-primary btn-sm">
            <Download size={15} /> Export PDF
          </a>
        </div>
      </div>

      <div className="card" style={{ marginBottom: 20, display: 'flex', gap: 14, flexWrap: 'wrap', alignItems: 'flex-end' }}>
        <div className="form-group" style={{ marginBottom: 0, minWidth: 180 }}>
          <label className="form-label">Filter by Category</label>
          <select className="select" value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="all">All Categories</option>
            <option value="bar_chart">Bar Chart</option>
            <option value="pie_chart">Pie Chart</option>
            <option value="line_graph">Line Graph</option>
            <option value="data_table">Data Table</option>
            <option value="flowchart">Flowchart</option>
          </select>
        </div>
        <div className="form-group" style={{ marginBottom: 0, minWidth: 220 }}>
          <label className="form-label">Filter by Model</label>
          <select className="select" value={modelName} onChange={(e) => setModelName(e.target.value)}>
            <option value="">All Evaluated Models</option>
            {uniqueModels.map((m) => (
              <option key={m} value={m}>{m}</option>
            ))}
          </select>
        </div>
      </div>

      <div className="grid-kpi" style={{ marginBottom: 20 }}>
        <div className="card">
          <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', fontWeight: 600 }}>Evaluated Questions</div>
          <div style={{ fontSize: '1.6rem', fontWeight: 700, marginTop: 4 }}>{summary.total_questions ?? 0}</div>
        </div>
        <div className="card">
          <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', fontWeight: 600 }}>Correct / Incorrect</div>
          <div style={{ fontSize: '1.6rem', fontWeight: 700, marginTop: 4 }}>
            <span style={{ color: 'var(--success)' }}>{summary.correct_count ?? 0}</span>
            {' / '}
            <span style={{ color: 'var(--danger)' }}>{(summary.total_questions ?? 0) - (summary.correct_count ?? 0)}</span>
          </div>
        </div>
        <div className="card">
          <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', fontWeight: 600 }}>Overall Accuracy</div>
          <div style={{ fontSize: '1.6rem', fontWeight: 700, marginTop: 4 }}>{summary.overall_accuracy ?? 0}%</div>
        </div>
        <div className="card">
          <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', fontWeight: 600 }}>Exact Match / Numerical</div>
          <div style={{ fontSize: '1.35rem', fontWeight: 700, marginTop: 6 }}>
            {summary.exact_match_accuracy ?? 0}% / {summary.numerical_accuracy != null ? `${summary.numerical_accuracy}%` : 'N/A'}
          </div>
        </div>
      </div>

      <div className="grid-2" style={{ marginBottom: 20 }}>
        <div className="card">
          <h3 className="card-title">Model Comparison</h3>
          <p className="card-sub">Overall vs Exact Match accuracy per evaluated model</p>
          {!(stats?.model_comparison?.length) ? (
            <div className="empty-state">No model evaluations recorded yet.</div>
          ) : (
            <div style={{ width: '100%', height: 240 }}>
              <ResponsiveContainer>
                <BarChart data={stats.model_comparison}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border-color)" />
                  <XAxis dataKey="model_name" tick={{ fontSize: 11, fill: 'var(--text-secondary)' }} />
                  <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 11, fill: 'var(--text-secondary)' }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="accuracy" name="Overall Accuracy %" fill="#2563eb" radius={[5, 5, 0, 0]} />
                  <Bar dataKey="exact_match_accuracy" name="Exact Match %" fill="#10b981" radius={[5, 5, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="card">
          <h3 className="card-title">Model Strengths &amp; Weaknesses</h3>
          <p className="card-sub">Derived automatically from category &amp; reasoning-type accuracy</p>
          {results.length === 0 ? (
            <div className="empty-state">Run evaluations to unlock automated strength/weakness diagnostics.</div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <div style={{ padding: 12, borderRadius: 10, background: 'var(--success-soft)' }}>
                <div style={{ fontWeight: 600, fontSize: '0.84rem', display: 'flex', alignItems: 'center', gap: 6, marginBottom: 6 }}>
                  <TrendingUp size={15} /> Strengths (&ge; 75% Accuracy)
                </div>
                <div style={{ fontSize: '0.83rem', display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                  {(stats?.strengths_weaknesses?.strengths || []).length > 0 ? (
                    stats.strengths_weaknesses.strengths.map((s) => (
                      <span key={s} className="badge badge-success">{s}</span>
                    ))
                  ) : (
                    <span>No categories/reasoning types &ge; 75% yet.</span>
                  )}
                </div>
              </div>
              <div style={{ padding: 12, borderRadius: 10, background: 'var(--danger-soft)' }}>
                <div style={{ fontWeight: 600, fontSize: '0.84rem', display: 'flex', alignItems: 'center', gap: 6, marginBottom: 6 }}>
                  <AlertCircle size={15} /> Weaknesses (&lt; 75% Accuracy)
                </div>
                <div style={{ fontSize: '0.83rem', display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                  {(stats?.strengths_weaknesses?.weaknesses || []).length > 0 ? (
                    stats.strengths_weaknesses.weaknesses.map((w) => (
                      <span key={w} className="badge badge-danger">{w}</span>
                    ))
                  ) : (
                    <span>All evaluated areas are scoring &ge; 75%!</span>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {results.length > 0 && (
        <div className="grid-2" style={{ marginBottom: 20 }}>
          <div className="card">
            <h3 className="card-title">Difficulty-wise Accuracy</h3>
            <div style={{ width: '100%', height: 220 }}>
              <ResponsiveContainer>
                <BarChart data={diffChart}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border-color)" />
                  <XAxis dataKey="name" tick={{ fontSize: 12, fill: 'var(--text-secondary)' }} />
                  <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 12, fill: 'var(--text-secondary)' }} />
                  <Tooltip />
                  <Bar dataKey="accuracy" fill="#8b5cf6" radius={[5, 5, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
          <div className="card">
            <h3 className="card-title">Reasoning-Type Accuracy</h3>
            <div style={{ width: '100%', height: 220 }}>
              <ResponsiveContainer>
                <BarChart data={reasonChart}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border-color)" />
                  <XAxis dataKey="name" tick={{ fontSize: 10, fill: 'var(--text-secondary)' }} />
                  <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 12, fill: 'var(--text-secondary)' }} />
                  <Tooltip />
                  <Bar dataKey="accuracy" fill="#06b6d4" radius={[5, 5, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      <div className="card">
        <h3 className="card-title">Detailed Question-by-Question Evaluation Results ({results.length})</h3>
        <p className="card-sub">Full audit trail with visual preview, verified ground truth, AI answer, and error analysis</p>
        {loading ? (
          <div style={{ textAlign: 'center', padding: 32 }}><RefreshCw size={22} className="spin" /></div>
        ) : results.length === 0 ? (
          <div className="empty-state">No evaluation results found. Run an evaluation in the Model Evaluation tab.</div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Visual</th>
                  <th>Question &amp; Meta</th>
                  <th>Model</th>
                  <th>Ground Truth</th>
                  <th>Model Answer</th>
                  <th>Result</th>
                  <th>Explanation / Error Analysis</th>
                </tr>
              </thead>
              <tbody>
                {results.map((r) => (
                  <tr key={r.id}>
                    <td style={{ width: 92 }}>
                      {r.image_url && (
                        <img
                          src={assetUrl(r.image_url)}
                          alt={r.image_title || r.image_id}
                          style={{ width: 82, height: 56, objectFit: 'contain', background: '#fff', borderRadius: 6, border: '1px solid var(--border-color)' }}
                        />
                      )}
                    </td>
                    <td style={{ maxWidth: 290 }}>
                      <div style={{ fontWeight: 500, marginBottom: 4 }}>{r.question_text}</div>
                      <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap' }}>
                        <StatusBadge status={r.category} />
                        <StatusBadge status={r.difficulty} />
                      </div>
                    </td>
                    <td className="mono" style={{ fontSize: '0.78rem' }}>{r.model_name}</td>
                    <td className="mono" style={{ fontWeight: 600 }}>{r.reference_answer}</td>
                    <td className="mono">{r.model_answer}</td>
                    <td>
                      {r.is_correct ? (
                        <span className="badge badge-success"><CheckCircle2 size={13} /> {r.accuracy_score}%</span>
                      ) : (
                        <span className="badge badge-danger"><XCircle size={13} /> 0%</span>
                      )}
                    </td>
                    <td style={{ fontSize: '0.8rem', maxWidth: 280 }}>
                      <div>{r.explanation}</div>
                      {r.error_analysis && (
                        <div style={{ color: 'var(--danger)', marginTop: 4 }}>{r.error_analysis}</div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
