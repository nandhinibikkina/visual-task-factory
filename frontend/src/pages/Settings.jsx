import React, { useEffect, useState } from 'react';
import { Settings as SettingsIcon, Save, CheckCircle2, AlertTriangle, Server } from 'lucide-react';
import { api } from '../api/client';
import { StatusBadge } from '../components/StatusBadge';

export default function Settings({ onProviderStatusChange, notify }) {
  const [providers, setProviders] = useState([]);
  const [geminiKey, setGeminiKey] = useState('');
  const [defaultModel, setDefaultModel] = useState('gemini-2.5-flash');
  const [tolerance, setTolerance] = useState(2.0);
  const [saving, setSaving] = useState(false);
  const [health, setHealth] = useState(null);

  const loadSettings = async () => {
    try {
      const [provs, h] = await Promise.all([api.listProviders(), api.health()]);
      setProviders(provs);
      setHealth(h);
      const gem = provs.find((p) => p.provider === 'gemini');
      if (gem) {
        setDefaultModel(gem.default_model);
        setTolerance(gem.numerical_tolerance_pct);
        onProviderStatusChange?.(gem.configured);
      }
    } catch (err) {
      notify('error', `Failed to fetch settings: ${err.message}`);
    }
  };

  useEffect(() => {
    loadSettings();
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload = {
        default_gemini_model: defaultModel,
        numerical_tolerance_pct: Number(tolerance),
      };
      if (geminiKey.trim()) {
        payload.gemini_api_key = geminiKey.trim();
      }
      const updated = await api.updateProviderSettings(payload);
      setGeminiKey('');
      onProviderStatusChange?.(updated.configured);
      await loadSettings();
      notify('success', 'Settings updated successfully!');
    } catch (err) {
      notify('error', `Failed to save settings: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  const gemini = providers.find((p) => p.provider === 'gemini');

  return (
    <div>
      <div style={{ marginBottom: 18 }}>
        <h2 style={{ margin: 0, fontSize: '1.35rem' }}>Platform &amp; AI Provider Settings</h2>
        <p style={{ margin: '4px 0 0', color: 'var(--text-muted)', fontSize: '0.88rem' }}>
          Configure your Google Gemini API key securely, select default models, and adjust evaluation tolerance.
        </p>
      </div>

      <div className="grid-2" style={{ alignItems: 'start' }}>
        <form className="card" onSubmit={handleSave}>
          <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <SettingsIcon size={17} /> Gemini &amp; Evaluation Configuration
          </h3>
          <p className="card-sub">
            API keys entered here are kept securely in backend runtime memory for this session. For persistent keys, set <span className="mono">GEMINI_API_KEY</span> in <span className="mono">.env</span>.
          </p>

          <div className="form-group">
            <label className="form-label">Google Gemini API Key</label>
            <input
              type="password"
              className="input"
              placeholder={gemini?.configured ? '•••••••••••••••• (configured — leave blank to keep)' : 'Enter AIza... Gemini API key'}
              value={geminiKey}
              onChange={(e) => setGeminiKey(e.target.value)}
            />
          </div>

          <div className="form-group">
            <label className="form-label">Default Gemini Vision Model</label>
            <select className="select" value={defaultModel} onChange={(e) => setDefaultModel(e.target.value)}>
              {(gemini?.available_models || ['gemini-2.5-flash', 'gemini-2.5-pro', 'gemini-2.0-flash']).map((m) => (
                <option key={m} value={m}>{m}</option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label className="form-label">Numerical Comparison Tolerance (%)</label>
            <input
              type="number"
              step="0.5"
              min="0"
              max="20"
              className="input"
              value={tolerance}
              onChange={(e) => setTolerance(e.target.value)}
            />
          </div>

          <button type="submit" className="btn btn-primary" disabled={saving}>
            <Save size={15} /> {saving ? 'Saving...' : 'Save Configuration'}
          </button>
        </form>

        <div className="card">
          <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <Server size={17} /> Registered Vision Providers &amp; Health
          </h3>
          <p className="card-sub">Modular provider registry ready for additional vision models</p>

          {health && (
            <div style={{ padding: 12, borderRadius: 10, background: 'var(--bg-surface-alt)', border: '1px solid var(--border-color)', marginBottom: 14, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontSize: '0.86rem', fontWeight: 600 }}>Backend API ({health.app} v{health.version})</span>
              <StatusBadge status="connected" />
            </div>
          )}

          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {providers.map((p) => (
              <div key={p.provider} style={{ padding: 14, borderRadius: 12, border: '1px solid var(--border-color)', background: 'var(--bg-surface-alt)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                  <strong style={{ fontSize: '0.92rem' }}>
                    {p.provider === 'gemini' ? 'Google Gemini Vision' : 'Demo Simulator (demo_mock)'}
                  </strong>
                  <div style={{ display: 'flex', gap: 6 }}>
                    {p.is_simulated && <StatusBadge status="simulated" />}
                    <StatusBadge status={p.configured ? 'connected' : 'unverified'} />
                  </div>
                </div>
                <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', marginBottom: 6, display: 'flex', alignItems: 'flex-start', gap: 6 }}>
                  {p.configured ? <CheckCircle2 size={15} color="var(--success)" style={{ flexShrink: 0, marginTop: 2 }} /> : <AlertTriangle size={15} color="var(--warning)" style={{ flexShrink: 0, marginTop: 2 }} />}
                  <span>{p.message}</span>
                </div>
                <div style={{ fontSize: '0.77rem', color: 'var(--text-muted)' }}>
                  Models: <span className="mono">{p.available_models.join(', ')}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
