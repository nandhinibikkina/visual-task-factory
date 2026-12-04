import React, { useRef, useState } from 'react';
import { UploadCloud, FileImage, Sparkles, AlertTriangle, CheckCircle2, RefreshCw, Plus } from 'lucide-react';
import { api, assetUrl } from '../api/client';
import { StatusBadge } from '../components/StatusBadge';

export default function UploadImages({ onNavigate, onSelectImage, notify }) {
  const fileInputRef = useRef(null);
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState('');
  const [dragging, setDragging] = useState(false);
  const [category, setCategory] = useState('bar_chart');
  const [title, setTitle] = useState('');
  const [difficulty, setDifficulty] = useState('medium');
  const [runAi, setRunAi] = useState(false);
  const [numQuestions, setNumQuestions] = useState(4);
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState(null);

  // Manual question form for uploaded images
  const [manualQ, setManualQ] = useState('');
  const [manualAns, setManualAns] = useState('');
  const [manualVerified, setManualVerified] = useState(true);
  const [addingManual, setAddingManual] = useState(false);

  const validateAndSetFile = (candidate) => {
    if (!candidate) return;
    const ext = candidate.name.split('.').pop()?.toLowerCase() || '';
    if (!['png', 'jpg', 'jpeg'].includes(ext)) {
      notify('error', 'Unsupported file format. Only PNG, JPG, and JPEG images are allowed.');
      return;
    }
    if (candidate.size > 10 * 1024 * 1024) {
      notify('error', 'File exceeds the 10 MB upload limit.');
      return;
    }
    setFile(candidate);
    if (!title) {
      setTitle(candidate.name.replace(/\.[^.]+$/, ''));
    }
    setPreviewUrl(URL.createObjectURL(candidate));
    setUploadResult(null);
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!file) {
      notify('error', 'Please select or drop a PNG, JPG, or JPEG image first.');
      return;
    }
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append('file', file);
      fd.append('category', category);
      fd.append('title', title);
      fd.append('difficulty', difficulty);
      fd.append('run_ai_analysis', String(runAi));
      fd.append('num_questions', String(numQuestions));

      const res = await api.uploadImage(fd);
      setUploadResult(res);
      onSelectImage(res.image.id);
      if (res.ai_analysis_status === 'not_configured') {
        notify('info', 'Image uploaded! AI analysis was skipped because GEMINI_API_KEY is not configured.');
      } else if (res.ai_analysis_status === 'error') {
        notify('error', `Image uploaded, but AI analysis failed: ${res.ai_message}`);
      } else {
        notify('success', 'Image uploaded successfully!');
      }
    } catch (err) {
      notify('error', `Upload failed: ${err.message}`);
    } finally {
      setUploading(false);
    }
  };

  const handleRunAiAnalysis = async () => {
    if (!uploadResult?.image?.id) return;
    setUploading(true);
    try {
      const res = await api.analyzeUploadedImage(uploadResult.image.id, numQuestions, 'gemini');
      setUploadResult((prev) => ({
        ...prev,
        image: res.image,
        ai_analysis_status: 'completed',
        generated_questions: res.questions,
      }));
      notify('success', 'AI analysis complete! Review candidate answers manually before treating as ground truth.');
    } catch (err) {
      notify('error', err.message);
    } finally {
      setUploading(false);
    }
  };

  const handleAddManualQuestion = async (e) => {
    e.preventDefault();
    if (!uploadResult?.image?.id) return;
    setAddingManual(true);
    try {
      const created = await api.createManualQuestion({
        image_id: uploadResult.image.id,
        question_text: manualQ,
        expected_answer: manualAns,
        difficulty,
        reasoning_type: 'value_extraction',
        verify_immediately: manualVerified,
      });
      setUploadResult((prev) => ({
        ...prev,
        generated_questions: [...(prev?.generated_questions || []), created],
      }));
      setManualQ('');
      setManualAns('');
      notify('success', 'Manual question added to uploaded image.');
    } catch (err) {
      notify('error', err.message);
    } finally {
      setAddingManual(false);
    }
  };

  return (
    <div>
      <div style={{ marginBottom: 18 }}>
        <h2 style={{ margin: 0, fontSize: '1.35rem' }}>User Image Upload &amp; Task Creation</h2>
        <p style={{ margin: '4px 0 0', color: 'var(--text-muted)', fontSize: '0.88rem' }}>
          Upload custom PNG, JPG, or JPEG charts/diagrams. Uploaded visuals require human review before ground-truth approval.
        </p>
      </div>

      <div className="alert-banner alert-warning">
        <AlertTriangle size={18} style={{ flexShrink: 0, marginTop: 2 }} />
        <div>
          <strong>Independent Ground-Truth Safeguard:</strong> User-uploaded images do not have structured source datasets.
          Any AI-proposed answers are marked <span className="mono">pending_manual_review</span> and must be verified by a human reviewer.
        </div>
      </div>

      <div className="grid-2" style={{ alignItems: 'start' }}>
        <form className="card" onSubmit={handleUpload}>
          <div
            className={`dropzone ${dragging ? 'dragging' : ''}`}
            onClick={() => fileInputRef.current?.click()}
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragging(false);
              validateAndSetFile(e.dataTransfer.files?.[0]);
            }}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".png,.jpg,.jpeg,image/png,image/jpeg"
              style={{ display: 'none' }}
              onChange={(e) => validateAndSetFile(e.target.files?.[0])}
            />
            <UploadCloud size={36} color="var(--accent)" />
            <div style={{ fontWeight: 600, marginTop: 10 }}>
              {file ? file.name : 'Drag & drop PNG, JPG, or JPEG here, or click to browse'}
            </div>
            <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginTop: 4 }}>
              Maximum size: 10 MB · Validated server-side via Pillow
            </div>
          </div>

          <div style={{ marginTop: 16 }}>
            <div className="form-group">
              <label className="form-label">Image Title</label>
              <input
                className="input"
                placeholder="e.g. Q3 Sales Bar Chart"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
              />
            </div>

            <div className="grid-2" style={{ gap: 12 }}>
              <div className="form-group">
                <label className="form-label">Category</label>
                <select className="select" value={category} onChange={(e) => setCategory(e.target.value)}>
                  <option value="bar_chart">Bar Chart</option>
                  <option value="pie_chart">Pie Chart</option>
                  <option value="line_graph">Line Graph</option>
                  <option value="data_table">Data Table</option>
                  <option value="flowchart">Flowchart</option>
                </select>
              </div>
              <div className="form-group">
                <label className="form-label">Target Difficulty</label>
                <select className="select" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
                  <option value="easy">Easy</option>
                  <option value="medium">Medium</option>
                  <option value="hard">Hard</option>
                </select>
              </div>
            </div>

            <div className="form-group">
              <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: '0.85rem', cursor: 'pointer' }}>
                <input type="checkbox" checked={runAi} onChange={(e) => setRunAi(e.target.checked)} />
                Run Gemini AI Image Understanding &amp; Candidate Questions on Upload
              </label>
            </div>

            {runAi && (
              <div className="form-group">
                <label className="form-label">Candidate Questions Count</label>
                <input
                  type="number"
                  min={1}
                  max={10}
                  className="input"
                  value={numQuestions}
                  onChange={(e) => setNumQuestions(e.target.value)}
                />
              </div>
            )}

            <button type="submit" className="btn btn-primary" style={{ width: '100%' }} disabled={uploading || !file}>
              {uploading ? <RefreshCw size={16} className="spin" /> : <FileImage size={16} />}
              {uploading ? 'Uploading & Validating...' : 'Upload Image'}
            </button>
          </div>
        </form>

        <div className="card">
          <h3 className="card-title">Image Preview &amp; Task Setup</h3>
          <p className="card-sub">Inspect uploaded image and create or review benchmark questions</p>

          {previewUrl ? (
            <div style={{ background: '#fff', borderRadius: 12, padding: 12, border: '1px solid var(--border-color)', textAlign: 'center', marginBottom: 16 }}>
              <img src={uploadResult ? assetUrl(uploadResult.image.image_url) : previewUrl} alt="Preview" style={{ maxWidth: '100%', maxHeight: 320, borderRadius: 8 }} />
            </div>
          ) : (
            <div className="empty-state">Select an image to preview it here.</div>
          )}

          {uploadResult && (
            <div>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12, flexWrap: 'wrap', gap: 8 }}>
                <span style={{ display: 'flex', alignItems: 'center', gap: 6, color: 'var(--success)', fontWeight: 600, fontSize: '0.88rem' }}>
                  <CheckCircle2 size={16} /> Saved as <span className="mono">{uploadResult.image.id}</span>
                </span>
                <div style={{ display: 'flex', gap: 8 }}>
                  <button type="button" className="btn btn-secondary btn-sm" onClick={handleRunAiAnalysis} disabled={uploading}>
                    <Sparkles size={14} /> AI Analyze (Gemini)
                  </button>
                  <button type="button" className="btn btn-primary btn-sm" onClick={() => onNavigate('verify')}>
                    Manual Review &amp; Verify
                  </button>
                </div>
              </div>

              <form onSubmit={handleAddManualQuestion} style={{ padding: 14, borderRadius: 12, background: 'var(--bg-surface-alt)', border: '1px solid var(--border-color)', marginBottom: 14 }}>
                <div style={{ fontWeight: 600, fontSize: '0.86rem', marginBottom: 10 }}>Add Question Manually</div>
                <div className="form-group">
                  <input
                    className="input"
                    required
                    placeholder="Enter question grounded in this uploaded visual..."
                    value={manualQ}
                    onChange={(e) => setManualQ(e.target.value)}
                  />
                </div>
                <div className="grid-2" style={{ gap: 10 }}>
                  <input
                    className="input"
                    required
                    placeholder="Verified reference answer"
                    value={manualAns}
                    onChange={(e) => setManualAns(e.target.value)}
                  />
                  <label style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: '0.82rem' }}>
                    <input type="checkbox" checked={manualVerified} onChange={(e) => setManualVerified(e.target.checked)} />
                    Mark human-verified
                  </label>
                </div>
                <button type="submit" className="btn btn-secondary btn-sm" style={{ marginTop: 10 }} disabled={addingManual}>
                  <Plus size={14} /> Add Question
                </button>
              </form>

              {(uploadResult.generated_questions || []).length > 0 && (
                <div>
                  <div style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: 8 }}>
                    Questions ({uploadResult.generated_questions.length})
                  </div>
                  {uploadResult.generated_questions.map((q) => (
                    <div key={q.id} style={{ padding: 10, borderRadius: 9, border: '1px solid var(--border-color)', marginBottom: 8 }}>
                      <div style={{ fontSize: '0.86rem', fontWeight: 500, marginBottom: 6 }}>{q.question_text}</div>
                      <div style={{ display: 'flex', gap: 6, alignItems: 'center', flexWrap: 'wrap' }}>
                        <span style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                          Answer: <strong>{q.ground_truth?.reference_answer || q.expected_answer}</strong>
                        </span>
                        <StatusBadge status={q.latest_verification?.validation_status || 'pending_manual_review'} />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
