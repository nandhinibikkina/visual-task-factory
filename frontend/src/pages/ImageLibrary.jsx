import React, { useEffect, useState } from 'react';
import { Eye, HelpCircle, ShieldCheck, Cpu, Trash2, Download, RefreshCw } from 'lucide-react';
import { api, assetUrl } from '../api/client';
import { StatusBadge } from '../components/StatusBadge';
import Modal from '../components/Modal';

export default function ImageLibrary({ onNavigate, onSelectImage, notify }) {
  const [images, setImages] = useState([]);
  const [loading, setLoading] = useState(true);
  const [category, setCategory] = useState('all');
  const [sourceMode, setSourceMode] = useState('all');
  const [difficulty, setDifficulty] = useState('all');
  const [inspected, setInspected] = useState(null);

  const loadImages = async () => {
    setLoading(true);
    try {
      const data = await api.listImages({ category, source_mode: sourceMode, difficulty });
      setImages(data);
    } catch (err) {
      notify('error', `Failed to load images: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadImages();
  }, [category, sourceMode, difficulty]);

  const openDetail = async (id) => {
    try {
      const detail = await api.getImageDetail(id);
      setInspected(detail);
    } catch (err) {
      notify('error', err.message);
    }
  };

  const handleDelete = async (id) => {
    try {
      await api.deleteImage(id);
      notify('success', `Deleted image ${id}`);
      if (inspected?.id === id) setInspected(null);
      loadImages();
    } catch (err) {
      notify('error', `Delete failed: ${err.message}`);
    }
  };

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 18, flexWrap: 'wrap', gap: 12 }}>
        <div>
          <h2 style={{ margin: 0, fontSize: '1.35rem' }}>Image Library</h2>
          <p style={{ margin: '4px 0 0', color: 'var(--text-muted)', fontSize: '0.88rem' }}>
            Browse all synthetic and user-uploaded visual reasoning tasks stored in SQLite.
          </p>
        </div>
        <button type="button" className="btn btn-secondary btn-sm" onClick={loadImages}>
          <RefreshCw size={15} /> Refresh
        </button>
      </div>

      <div className="card" style={{ marginBottom: 20, display: 'flex', gap: 14, flexWrap: 'wrap', alignItems: 'flex-end' }}>
        <div className="form-group" style={{ marginBottom: 0, minWidth: 180 }}>
          <label className="form-label">Category</label>
          <select className="select" value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="all">All Categories</option>
            <option value="bar_chart">Bar Chart</option>
            <option value="pie_chart">Pie Chart</option>
            <option value="line_graph">Line Graph</option>
            <option value="data_table">Data Table</option>
            <option value="flowchart">Flowchart</option>
          </select>
        </div>

        <div className="form-group" style={{ marginBottom: 0, minWidth: 160 }}>
          <label className="form-label">Source Mode</label>
          <select className="select" value={sourceMode} onChange={(e) => setSourceMode(e.target.value)}>
            <option value="all">All Sources</option>
            <option value="synthetic">Synthetic</option>
            <option value="uploaded">User Uploaded</option>
          </select>
        </div>

        <div className="form-group" style={{ marginBottom: 0, minWidth: 150 }}>
          <label className="form-label">Difficulty</label>
          <select className="select" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
            <option value="all">All Difficulties</option>
            <option value="easy">Easy</option>
            <option value="medium">Medium</option>
            <option value="hard">Hard</option>
          </select>
        </div>
      </div>

      {loading ? (
        <div className="card" style={{ textAlign: 'center', padding: 44 }}>
          <RefreshCw size={22} className="spin" />
        </div>
      ) : images.length === 0 ? (
        <div className="card empty-state">
          No visual images match the current filter. Generate synthetic visuals or upload one!
        </div>
      ) : (
        <div className="grid-3">
          {images.map((img) => (
            <div key={img.id} className="card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <div
                style={{
                  background: '#ffffff',
                  borderRadius: 10,
                  padding: 8,
                  border: '1px solid var(--border-color)',
                  height: 190,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  overflow: 'hidden',
                  cursor: 'pointer',
                }}
                onClick={() => openDetail(img.id)}
              >
                <img
                  src={assetUrl(img.image_url)}
                  alt={img.title}
                  style={{ maxWidth: '100%', maxHeight: '100%', objectFit: 'contain' }}
                />
              </div>

              <div>
                <div style={{ fontWeight: 600, fontSize: '0.94rem', marginBottom: 6 }}>{img.title || img.filename}</div>
                <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginBottom: 6 }}>
                  <StatusBadge status={img.category} />
                  <StatusBadge status={img.source_mode} />
                  <StatusBadge status={img.difficulty} />
                </div>
                <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                  <span className="mono">{img.id}</span> · {img.question_count} Qs · {img.verified_count} Verified
                </div>
              </div>

              <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginTop: 'auto' }}>
                <button type="button" className="btn btn-secondary btn-sm" onClick={() => openDetail(img.id)}>
                  <Eye size={13} /> Inspect
                </button>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => {
                    onSelectImage(img.id);
                    onNavigate('questions');
                  }}
                >
                  <HelpCircle size={13} /> Questions
                </button>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => {
                    onSelectImage(img.id);
                    onNavigate('verify');
                  }}
                >
                  <ShieldCheck size={13} /> Verify
                </button>
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  onClick={() => {
                    onSelectImage(img.id);
                    onNavigate('evaluate');
                  }}
                >
                  <Cpu size={13} /> Eval
                </button>
                <button type="button" className="btn btn-danger btn-sm" onClick={() => handleDelete(img.id)}>
                  <Trash2 size={13} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      <Modal open={Boolean(inspected)} title={inspected?.title || 'Image Details'} onClose={() => setInspected(null)}>
        {inspected && (
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12, flexWrap: 'wrap', gap: 8 }}>
              <div style={{ display: 'flex', gap: 6 }}>
                <StatusBadge status={inspected.category} />
                <StatusBadge status={inspected.subtype} />
                <StatusBadge status={inspected.source_mode} />
                <StatusBadge status={inspected.difficulty} />
              </div>
              <a href={assetUrl(inspected.image_url)} download={inspected.filename} className="btn btn-secondary btn-sm">
                <Download size={14} /> Download
              </a>
            </div>
            <div style={{ background: '#fff', borderRadius: 10, padding: 12, textAlign: 'center', marginBottom: 16 }}>
              <img src={assetUrl(inspected.image_url)} alt={inspected.title} style={{ maxWidth: '100%', maxHeight: 400 }} />
            </div>
            {inspected.source_dataset && (
              <div>
                <h4 style={{ margin: '0 0 8px', fontSize: '0.9rem' }}>Original Structured Source Dataset</h4>
                <pre className="mono" style={{ background: 'var(--bg-surface-alt)', padding: 12, borderRadius: 10, fontSize: '0.78rem', overflow: 'auto', maxHeight: 240 }}>
                  {JSON.stringify(inspected.source_dataset.structured_data, null, 2)}
                </pre>
              </div>
            )}
            {inspected.ai_summary && (
              <div>
                <h4 style={{ margin: '0 0 8px', fontSize: '0.9rem' }}>AI Uploaded Image Summary</h4>
                <pre className="mono" style={{ background: 'var(--bg-surface-alt)', padding: 12, borderRadius: 10, fontSize: '0.78rem', overflow: 'auto', maxHeight: 240 }}>
                  {JSON.stringify(inspected.ai_summary, null, 2)}
                </pre>
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
}
