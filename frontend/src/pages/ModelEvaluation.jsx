import React, { useEffect, useState } from 'react';
import { Cpu, Play, AlertTriangle, RefreshCw, CheckCircle2, XCircle, BarChart3 } from 'lucide-react';
import { api, assetUrl } from '../api/client';
import { StatusBadge, formatLabel } from '../components/StatusBadge';

export default function ModelEvaluation({ selectedImageId, onSelectImage, onNavigate, notify }) {
  const [images, setImages] = useState([]);
  const [imageId, setImageId] = useState(selectedImageId || '');
  const [questions, setQuestions] = useState([]);
  const [selectedQIds, setSelectedQIds] = useState([]);
  const [providers, setProviders] = useState([]);
  const [providerName, setProviderName] = useState('gemini');
  const [modelName, setModelName] = useState('gemini-2.5-flash');
  const [running, setRunning] = useState(false);
  const [summary, setSummary] = useState(null);

  useEffect(() => {
    Promise.all([api.listImages(), api.listProviders()])
      .then(([imgs, provs]) => {
        setImages(imgs);
        setProviders(provs);
        const gemini = provs.find((p) => p.provider === 'gemini');
        if (gemini && !gemini.configured) {
          // Keep gemini selected by default so user sees clear configuration warning, or they can switch to demo_mock
          setModelName(gemini.default_model || 'gemini-2.5-flash');
        } else if (gemini) {
          setModelName(gemini.default_model || 'gemini-2.5-flash');
        }
        if (!imageId && imgs.length > 0) {
          setImageId(imgs[0].id);
          onSelectImage(imgs[0].id);
        }
      })
      .catch((err) => notify('error', err.message));
  }, []);

  useEffect(() => {
    if (selectedImageId && selectedImageId !== imageId) {
      setImageId(selectedImageId);
    }
  }, [selectedImageId]);

  useEffect(() => {
    if (!imageId) return;
    api.getQuestions(imageId)
      .then((qs) => {
        setQuestions(qs);
        setSelectedQIds(qs.filter((q) => q.ground_truth?.is_verified).map((q) => q.id));
      })
      .catch((err) => notify('error', err.message));
  }, [imageId]);

  const activeProvider = providers.find((p) => p.provider === providerName);
  const currentImage = images.find((i) => i.id === imageId);

  const handleProviderChange = (newProv) => {
    setProviderName(newProv);
    const pObj = providers.find((p) => p.provider === newProv);
    if (pObj) {
      setModelName(pObj.default_model || pObj.available_models?.[0] || '');
    }
  };

  const toggleQ = (qid) => {
    setSelectedQIds((prev) => (prev.includes(qid) ? prev.filter((id) => id !== qid) : [...prev, qid]));
  };

  const handleEvaluate = async () => {
    if (!imageId || selectedQIds.length === 0) {
      notify('error', 'Select an image and at least one verified question.');
      return;
    }
    setRunning(true);
    try {
      const res = await api.evaluateModel({
        image_id: imageId,
        question_ids: selectedQIds,
        provider: providerName,
        model_name: modelName,
      });
      setSummary(res);
      notify('success', `Evaluation completed (${res.overall_accuracy}% accuracy across ${res.total_questions} question(s)).`);
    } catch (err) {
      notify('error', err.message);
    } finally {
      setRunning(false);
    }
  };

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 18, flexWrap: 'wrap', gap: 12 }}>
        <div>
          <h2 style={{ margin: 0, fontSize: '1.35rem' }}>AI Vision Model Evaluation</h2>
          <p style={{ margin: '4px 0 0', color: 'var(--text-muted)', fontSize: '0.88rem' }}>
            Send verified visual reasoning tasks to Google Gemini Vision (or local Demo Simulator) and measure accuracy.
          </p>
        </div>
        <button type="button" className="btn btn-secondary btn-sm" onClick={() => onNavigate('results')}>
          <BarChart3 size={15} /> View All Results &amp; Reports
        </button>
      </div>

      {activeProvider && !activeProvider.configured && (
        <div className="alert-banner alert-warning">
          <AlertTriangle size={18} style={{ flexShrink: 0, marginTop: 2 }} />
          <div style={{ flex: 1 }}>
            <strong>Gemini API Key Required for Live Evaluation:</strong> {activeProvider.message}
            <div style={{ marginTop: 8, display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              <button type="button" className="btn btn-primary btn-sm" onClick={() => onNavigate('settings')}>
                Configure API Key in Settings
              </button>
              <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleProviderChange('demo_mock')}>
                Switch to Local Demo Simulator
              </button>
            </div>
          </div>
        </div>
      )}

      {activeProvider?.is_simulated && (
        <div className="alert-banner alert-info">
          <AlertTriangle size={18} style={{ flexShrink: 0, marginTop: 2 }} />
          <div>
            <strong>Simulated Mode Active:</strong> <span className="mono">demo_mock</span> produces deterministic simulated responses for offline testing and never claims to be a real AI model.
          </div>
        </div>
      )}

      <div className="grid-2" style={{ alignItems: 'start', marginBottom: 20 }}>
        <div className="card">
          <div className="form-group">
            <label className="form-label">Select Visual Task</label>
            <select
              className="select"
              value={imageId}
              onChange={(e) => {
                setImageId(e.target.value);
                onSelectImage(e.target.value);
                setSummary(null);
              }}
            >
              {images.map((img) => (
                <option key={img.id} value={img.id}>
                  {img.title || img.filename} ({formatLabel(img.category)} · {img.verified_count}/{img.question_count} verified)
                </option>
              ))}
            </select>
          </div>

          <div className="grid-2" style={{ gap: 12 }}>
            <div className="form-group">
              <label className="form-label">Vision Provider</label>
              <select className="select" value={providerName} onChange={(e) => handleProviderChange(e.target.value)}>
                {providers.map((p) => (
                  <option key={p.provider} value={p.provider}>
                    {p.provider === 'gemini' ? 'Google Gemini Vision' : 'Demo Simulator (Local Testing Only)'}
                  </option>
                ))}
              </select>
            </div>
            <div className="form-group">
              <label className="form-label">Model</label>
              <select className="select" value={modelName} onChange={(e) => setModelName(e.target.value)}>
                {(activeProvider?.available_models || ['gemini-2.5-flash']).map((m) => (
                  <option key={m} value={m}>
                    {m}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div style={{ fontWeight: 600, fontSize: '0.84rem', marginBottom: 8 }}>
            Select Verified Questions ({selectedQIds.length} selected)
          </div>
          {questions.length === 0 ? (
            <div className="empty-state">No questions found for this visual.</div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8, maxHeight: 280, overflowY: 'auto', marginBottom: 14 }}>
              {questions.map((q) => {
                const isVerified = Boolean(q.ground_truth?.is_verified);
                return (
                  <label
                    key={q.id}
                    style={{
                      display: 'flex',
                      gap: 10,
                      alignItems: 'flex-start',
                      padding: 10,
                      borderRadius: 10,
                      border: '1px solid var(--border-color)',
                      background: 'var(--bg-surface-alt)',
                      opacity: isVerified ? 1 : 0.6,
                      cursor: isVerified ? 'pointer' : 'not-allowed',
                    }}
                  >
                    <input
                      type="checkbox"
                      disabled={!isVerified}
                      checked={selectedQIds.includes(q.id)}
                      onChange={() => toggleQ(q.id)}
                    />
                    <div style={{ flex: 1, fontSize: '0.84rem' }}>
                      <div style={{ fontWeight: 500 }}>{q.question_text}</div>
                      <div style={{ display: 'flex', gap: 6, marginTop: 4, flexWrap: 'wrap' }}>
                        <StatusBadge status={q.difficulty} />
                        <StatusBadge status={q.reasoning_type} />
                        {!isVerified && <StatusBadge status="unverified" />}
                      </div>
                    </div>
                  </label>
                );
              })}
            </div>
          )}

          <button
            type="button"
            className="btn btn-primary"
            style={{ width: '100%' }}
            disabled={running || selectedQIds.length === 0 || (activeProvider && !activeProvider.configured)}
            onClick={handleEvaluate}
          >
            {running ? <RefreshCw size={16} className="spin" /> : <Play size={16} />}
            {running ? 'Evaluating Model...' : 'Run Visual Evaluation'}
          </button>
        </div>

        <div className="card">
          <h3 className="card-title">Visual Under Evaluation</h3>
          <p className="card-sub">{currentImage ? currentImage.title : 'Select an image'}</p>
          {currentImage ? (
            <div style={{ background: '#fff', borderRadius: 12, padding: 12, border: '1px solid var(--border-color)', textAlign: 'center' }}>
              <img src={assetUrl(currentImage.image_url)} alt={currentImage.title} style={{ maxWidth: '100%', maxHeight: 330 }} />
            </div>
          ) : (
            <div className="empty-state">No image selected.</div>
          )}
        </div>
      </div>

      {summary && (
        <div className="card">
          <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <Cpu size={18} /> Evaluation Run Summary (<span className="mono">{summary.evaluation_run_id}</span>)
          </h3>
          <p className="card-sub">
            Provider: <strong>{summary.provider}</strong> · Model: <strong className="mono">{summary.model_name}</strong>
          </p>

          <div className="grid-kpi" style={{ marginBottom: 16 }}>
            <div className="card" style={{ background: 'var(--bg-surface-alt)' }}>
              <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>Overall Accuracy</div>
              <div style={{ fontSize: '1.5rem', fontWeight: 700 }}>{summary.overall_accuracy}%</div>
              <div style={{ fontSize: '0.78rem' }}>{summary.correct_count} / {summary.total_questions} Correct</div>
            </div>
            <div className="card" style={{ background: 'var(--bg-surface-alt)' }}>
              <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>Exact Match Accuracy</div>
              <div style={{ fontSize: '1.5rem', fontWeight: 700 }}>{summary.exact_match_accuracy}%</div>
            </div>
            <div className="card" style={{ background: 'var(--bg-surface-alt)' }}>
              <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>Numerical Accuracy</div>
              <div style={{ fontSize: '1.5rem', fontWeight: 700 }}>
                {summary.numerical_accuracy != null ? `${summary.numerical_accuracy}%` : 'N/A'}
              </div>
            </div>
          </div>

          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Question</th>
                  <th>Reference Answer</th>
                  <th>Model Answer</th>
                  <th>Status</th>
                  <th>Latency</th>
                  <th>Explanation / Error Analysis</th>
                </tr>
              </thead>
              <tbody>
                {summary.results.map((r) => (
                  <tr key={r.id}>
                    <td style={{ maxWidth: 320 }}>{r.question_text}</td>
                    <td className="mono" style={{ fontWeight: 600 }}>{r.reference_answer}</td>
                    <td className="mono">{r.model_answer}</td>
                    <td>
                      {r.is_correct ? (
                        <span className="badge badge-success"><CheckCircle2 size={13} /> PASS</span>
                      ) : (
                        <span className="badge badge-danger"><XCircle size={13} /> FAIL</span>
                      )}
                    </td>
                    <td className="mono">{r.latency_ms ? `${r.latency_ms} ms` : '—'}</td>
                    <td style={{ fontSize: '0.82rem', maxWidth: 320 }}>
                      {r.error_analysis || r.explanation}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
