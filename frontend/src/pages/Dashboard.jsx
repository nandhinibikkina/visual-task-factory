import React, { useEffect, useState } from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  PieChart,
  Pie,
  Cell,
  CartesianGrid,
  Legend,
} from 'recharts';
import {
  Images,
  UploadCloud,
  HelpCircle,
  ShieldCheck,
  Cpu,
  Target,
  Activity,
  RefreshCw,
  ArrowRight,
} from 'lucide-react';
import { api } from '../api/client';
import { formatLabel } from '../components/StatusBadge';

const CHART_COLORS = ['#2563eb', '#10b981', '#f59e0b', '#8b5cf6', '#06b6d4', '#ef4444'];

function KpiCard({ title, value, subtitle, icon: Icon, color }) {
  return (
    <div className="card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
      <div>
        <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', fontWeight: 600 }}>{title}</div>
        <div style={{ fontSize: '1.7rem', fontWeight: 700, margin: '6px 0 4px', color: 'var(--text-primary)' }}>
          {value}
        </div>
        {subtitle && <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>{subtitle}</div>}
      </div>
      <div
        style={{
          width: 40,
          height: 40,
          borderRadius: 11,
          background: `${color}1a`,
          color,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        <Icon size={20} />
      </div>
    </div>
  );
}

export default function Dashboard({ onNavigate, notify }) {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadStats = async () => {
    setLoading(true);
    try {
      const data = await api.getDashboardStats();
      setStats(data);
    } catch (err) {
      notify('error', `Failed to load dashboard stats: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadStats();
  }, []);

  if (loading && !stats) {
    return (
      <div className="card" style={{ textAlign: 'center', padding: 48 }}>
        <RefreshCw size={24} className="spin" />
        <p style={{ marginTop: 10, color: 'var(--text-muted)' }}>Loading live benchmark metrics...</p>
      </div>
    );
  }

  const catData = (stats?.category_distribution || []).map((d) => ({
    name: formatLabel(d.category),
    count: d.count,
  }));

  const diffData = (stats?.difficulty_distribution || []).map((d) => ({
    name: formatLabel(d.difficulty),
    count: d.count,
  }));

  const accCatData = (stats?.accuracy_by_category || []).map((d) => ({
    name: formatLabel(d.category),
    accuracy: d.accuracy,
  }));

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 18, flexWrap: 'wrap', gap: 12 }}>
        <div>
          <h2 style={{ margin: 0, fontSize: '1.35rem' }}>Platform Overview</h2>
          <p style={{ margin: '4px 0 0', color: 'var(--text-muted)', fontSize: '0.88rem' }}>
            Real-time statistics computed directly from stored visual tasks, verified ground truth, and AI evaluations.
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10 }}>
          <button type="button" className="btn btn-secondary btn-sm" onClick={loadStats}>
            <RefreshCw size={15} /> Refresh
          </button>
          <button type="button" className="btn btn-primary btn-sm" onClick={() => onNavigate('generate')}>
            New Visual Task <ArrowRight size={15} />
          </button>
        </div>
      </div>

      <div className="grid-kpi">
        <KpiCard
          title="Generated & Total Images"
          value={stats?.total_images ?? 0}
          subtitle={`${stats?.synthetic_images ?? 0} synthetic · ${stats?.uploaded_images ?? 0} uploaded`}
          icon={Images}
          color="#2563eb"
        />
        <KpiCard
          title="Total Questions"
          value={stats?.total_questions ?? 0}
          subtitle={`${stats?.verified_answers ?? 0} verified · ${stats?.pending_verification ?? 0} pending`}
          icon={HelpCircle}
          color="#8b5cf6"
        />
        <KpiCard
          title="Verified Answers"
          value={stats?.verified_answers ?? 0}
          subtitle="Programmatic & manual GT"
          icon={ShieldCheck}
          color="#10b981"
        />
        <KpiCard
          title="Completed Evaluations"
          value={stats?.completed_evaluations ?? 0}
          subtitle={`${stats?.evaluated_models_count ?? 0} model(s) evaluated`}
          icon={Cpu}
          color="#06b6d4"
        />
        <KpiCard
          title="Overall Model Accuracy"
          value={stats?.overall_model_accuracy != null ? `${stats.overall_model_accuracy}%` : '—'}
          subtitle={
            stats?.exact_match_accuracy != null
              ? `Exact: ${stats.exact_match_accuracy}%`
              : 'Run an evaluation to measure'
          }
          icon={Target}
          color="#f59e0b"
        />
      </div>

      <div className="grid-2" style={{ marginBottom: 20 }}>
        <div className="card">
          <h3 className="card-title">Category Distribution</h3>
          <p className="card-sub">Visual tasks across bar, pie, line, table, and flowchart categories</p>
          {catData.length === 0 ? (
            <div className="empty-state">No images yet. Generate synthetic charts or upload an image.</div>
          ) : (
            <div style={{ width: '100%', height: 260 }}>
              <ResponsiveContainer>
                <BarChart data={catData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border-color)" />
                  <XAxis dataKey="name" tick={{ fontSize: 12, fill: 'var(--text-secondary)' }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: 'var(--text-secondary)' }} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#2563eb" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="card">
          <h3 className="card-title">Question Difficulty Distribution</h3>
          <p className="card-sub">Breakdown of Easy, Medium, and Hard visual reasoning tasks</p>
          {diffData.length === 0 ? (
            <div className="empty-state">No questions generated yet.</div>
          ) : (
            <div style={{ width: '100%', height: 260 }}>
              <ResponsiveContainer>
                <PieChart>
                  <Pie
                    data={diffData}
                    dataKey="count"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    outerRadius={88}
                    label={({ name, percent }) => `${name} (${(percent * 100).toFixed(0)}%)`}
                  >
                    {diffData.map((entry, idx) => (
                      <Cell key={entry.name} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      <div className="grid-2" style={{ marginBottom: 20 }}>
        <div className="card">
          <h3 className="card-title">Model Accuracy by Category</h3>
          <p className="card-sub">Performance breakdown across visual reasoning categories</p>
          {accCatData.length === 0 ? (
            <div className="empty-state">No completed evaluations yet. Go to Model Evaluation to run benchmarks.</div>
          ) : (
            <div style={{ width: '100%', height: 250 }}>
              <ResponsiveContainer>
                <BarChart data={accCatData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border-color)" />
                  <XAxis dataKey="name" tick={{ fontSize: 12, fill: 'var(--text-secondary)' }} />
                  <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 12, fill: 'var(--text-secondary)' }} />
                  <Tooltip />
                  <Bar dataKey="accuracy" fill="#10b981" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="card">
          <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <Activity size={17} /> Recent Activity
          </h3>
          <p className="card-sub">Latest generated visuals, uploads, and model evaluation events</p>
          {!stats?.recent_activities?.length ? (
            <div className="empty-state">No activity recorded yet.</div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {stats.recent_activities.map((act, idx) => (
                <div
                  key={`${act.entity_id}-${idx}`}
                  style={{
                    padding: '10px 12px',
                    borderRadius: 10,
                    background: 'var(--bg-surface-alt)',
                    border: '1px solid var(--border-color)',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    gap: 12,
                  }}
                >
                  <div style={{ fontSize: '0.85rem', fontWeight: 500 }}>{act.title}</div>
                  <div className="mono" style={{ fontSize: '0.73rem', color: 'var(--text-muted)', flexShrink: 0 }}>
                    {new Date(act.timestamp).toLocaleTimeString()}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
