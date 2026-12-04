import React, { useEffect, useState } from 'react';
import { HelpCircle, Sparkles, ShieldCheck, RefreshCw, Plus } from 'lucide-react';
import { api, assetUrl } from '../api/client';
import { StatusBadge, formatLabel } from '../components/StatusBadge';

export default function QuestionGenerator({ selectedImageId, onSelectImage, onNavigate, notify }) {
  const [images, setImages] = useState([]);
  const [imageId, setImageId] = useState(selectedImageId || '');
  const [questions, setQuestions] = useState([]);
  const [count, setCount] = useState(6);
  const [difficulty, setDifficulty] = useState('');
  const [diverse, setDiverse] = useState(true);
  const [autoVerify, setAutoVerify] = useState(false);
  const [loading, setLoading] = useState(false);

  // Manual question form
  const [manualText, setManualText] = useState('');
  const [manualAns, setManualAns] = useState('');
  const [manualDiff, setManualDiff] = useState('medium');
  const [manualReason, setManualReason] = useState('value_extraction');

  useEffect(() => {
    api.listImages().then((imgs) => {
      setImages(imgs);
      if (!imageId && imgs.length > 0) {
        setImageId(imgs[0].id);
        onSelectImage(imgs[0].id);
      }
    }).catch((err) => notify('error', err.message));
  }, []);

  useEffect(() => {
    if (selectedImageId && selectedImageId !== imageId) {
      setImageId(selectedImageId);
    }
  }, [selectedImageId]);

  const loadQuestions = async (targetId) => {
    if (!targetId) return;
    try {
      const qs = await api.getQuestions(targetId);
      setQuestions(qs);
    } catch (err) {
      notify('error', err.message);
    }
  };

  useEffect(() => {
    if (imageId) loadQuestions(imageId);
  }, [imageId]);

  const currentImage = images.find((i) => i.id === imageId);

  const handleGenerate = async (e) => {
    e.preventDefault();
    if (!imageId) return;
    setLoading(true);
    try {
      const created = await api.generateQuestions({
        image_id: imageId,
        count: Number(count),
        difficulty: difficulty || null,
        include_all_reasoning_types: diverse,
        auto_verify: autoVerify,
      });
      await loadQuestions(imageId);
      notify('success', `Generated ${created.length} visual reasoning question(s).`);
    } catch (err) {
      notify('error', `Question generation failed: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleManualAdd = async (e) => {
    e.preventDefault();
    if (!imageId) return;
    setLoading(true);
    try {
      await api.createManualQuestion({
        image_id: imageId,
        question_text: manualText,
        expected_answer: manualAns,
        difficulty: manualDiff,
        reasoning_type: manualReason,
        verify_immediately: false,
      });
      setManualText('');
      setManualAns('');
      await loadQuestions(imageId);
      notify('success', 'Custom question added (pending verification).');
    } catch (err) {
      notify('error', err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 18, flexWrap: 'wrap', gap: 12 }}>
        <div>
          <h2 style={{ margin: 0, fontSize: '1.35rem' }}>Automatic Question Generator</h2>
          <p style={{ margin: '4px 0 0', color: 'var(--text-muted)', fontSize: '0.88rem' }}>
            Generate grounded Easy, Medium, and Hard visual reasoning tasks across 8 reasoning dimensions.
          </p>
        </div>
        {imageId && (
          <button type="button" className="btn btn-primary btn-sm" onClick={() => onNavigate('verify')}>
            <ShieldCheck size={15} /> Go to Answer Verification
          </button>
        )}
      </div>

      <div className="grid-2" style={{ alignItems: 'start', marginBottom: 20 }}>
        <form className="card" onSubmit={handleGenerate}>
          <div className="form-group">
            <label className="form-label">Select Target Visual</label>
            <select
              className="select"
              value={imageId}
              onChange={(e) => {
                setImageId(e.target.value);
                onSelectImage(e.target.value);
              }}
            >
              {images.length === 0 && <option value="">No images available</option>}
              {images.map((img) => (
                <option key={img.id} value={img.id}>
                  {img.title || img.filename} ({formatLabel(img.category)} · {img.source_mode})
                </option>
              ))}
            </select>
          </div>

          <div className="grid-2" style={{ gap: 12 }}>
            <div className="form-group">
              <label className="form-label">Questions to Generate</label>
              <input type="number" min={1} max={15} className="input" value={count} onChange={(e) => setCount(e.target.value)} />
            </div>
            <div className="form-group">
              <label className="form-label">Preferred Difficulty</label>
              <select className="select" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
                <option value="">Mixed (Easy / Medium / Hard)</option>
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
              </select>
            </div>
          </div>

          <div className="form-group">
            <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: '0.85rem', cursor: 'pointer' }}>
              <input type="checkbox" checked={diverse} onChange={(e) => setDiverse(e.target.checked)} />
              Maximize reasoning type diversity
            </label>
          </div>

          <div className="form-group">
            <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: '0.85rem', cursor: 'pointer' }}>
              <input type="checkbox" checked={autoVerify} onChange={(e) => setAutoVerify(e.target.checked)} />
              Run independent verification engine immediately
            </label>
          </div>

          <button type="submit" className="btn btn-primary" style={{ width: '100%' }} disabled={loading || !imageId}>
            {loading ? <RefreshCw size={16} className="spin" /> : <Sparkles size={16} />}
            Generate Grounded Questions
          </button>

          <hr style={{ border: 'none', borderTop: '1px solid var(--border-color)', margin: '20px 0' }} />

          <div style={{ fontWeight: 600, fontSize: '0.9rem', marginBottom: 10 }}>Or Add Custom Question</div>
          <div className="form-group">
            <input
              className="input"
              placeholder="Question text..."
              value={manualText}
              onChange={(e) => setManualText(e.target.value)}
            />
          </div>
          <div className="grid-2" style={{ gap: 10 }}>
            <input
              className="input"
              placeholder="Expected answer"
              value={manualAns}
              onChange={(e) => setManualAns(e.target.value)}
            />
            <select className="select" value={manualDiff} onChange={(e) => setManualDiff(e.target.value)}>
              <option value="easy">Easy</option>
              <option value="medium">Medium</option>
              <option value="hard">Hard</option>
            </select>
          </div>
          <div className="form-group" style={{ marginTop: 10 }}>
            <select className="select" value={manualReason} onChange={(e) => setManualReason(e.target.value)}>
              <option value="object_identification">Object Identification</option>
              <option value="value_extraction">Value Extraction</option>
              <option value="comparison">Comparison</option>
              <option value="counting">Counting</option>
              <option value="mathematical_reasoning">Mathematical Reasoning</option>
              <option value="relationship_understanding">Relationship Understanding</option>
              <option value="trend_analysis">Trend Analysis</option>
              <option value="multi_step_reasoning">Multi-Step Reasoning</option>
            </select>
          </div>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            disabled={!imageId || !manualText.trim() || !manualAns.trim() || loading}
            onClick={handleManualAdd}
          >
            <Plus size={14} /> Add Manual Question
          </button>
        </form>

        <div className="card">
          <h3 className="card-title">Selected Visual Preview</h3>
          <p className="card-sub">{currentImage ? `${currentImage.title} (${currentImage.id})` : 'No image selected'}</p>
          {currentImage ? (
            <div style={{ background: '#fff', borderRadius: 12, padding: 12, border: '1px solid var(--border-color)', textAlign: 'center' }}>
              <img src={assetUrl(currentImage.image_url)} alt={currentImage.title} style={{ maxWidth: '100%', maxHeight: 340 }} />
            </div>
          ) : (
            <div className="empty-state">Select or generate an image first.</div>
          )}
        </div>
      </div>

      <div className="card">
        <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <HelpCircle size={17} /> Questions for Selected Image ({questions.length})
        </h3>
        <p className="card-sub">Each question includes reasoning classification, difficulty, and verification state</p>
        {questions.length === 0 ? (
          <div className="empty-state">No questions generated for this visual yet. Click Generate Grounded Questions above.</div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Question ID</th>
                  <th>Question Text</th>
                  <th>Reasoning Type</th>
                  <th>Difficulty</th>
                  <th>Expected Answer</th>
                  <th>Verification</th>
                </tr>
              </thead>
              <tbody>
                {questions.map((q) => (
                  <tr key={q.id}>
                    <td className="mono" style={{ fontSize: '0.78rem' }}>{q.id}</td>
                    <td style={{ maxWidth: 380 }}>{q.question_text}</td>
                    <td><StatusBadge status={q.reasoning_type} /></td>
                    <td><StatusBadge status={q.difficulty} /></td>
                    <td className="mono" style={{ fontWeight: 600 }}>{q.expected_answer}</td>
                    <td>
                      <StatusBadge
                        status={q.latest_verification?.validation_status || (q.ground_truth?.is_verified ? 'verified' : 'unverified')}
                      />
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
