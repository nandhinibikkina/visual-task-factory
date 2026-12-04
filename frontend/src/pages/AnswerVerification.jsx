import React, { useEffect, useState } from 'react';
import { ShieldCheck, CheckCircle2, AlertTriangle, RefreshCw, Cpu, FlaskConical } from 'lucide-react';
import { api, assetUrl } from '../api/client';
import { StatusBadge, formatLabel } from '../components/StatusBadge';

export default function AnswerVerification({ selectedImageId, onSelectImage, onNavigate, notify }) {
  const [images, setImages] = useState([]);
  const [imageId, setImageId] = useState(selectedImageId || '');
  const [questions, setQuestions] = useState([]);
  const [verifying, setVerifying] = useState(false);
  const [manualEdits, setManualEdits] = useState({});

  // Interactive answer checker
  const [checkQid, setCheckQid] = useState('');
  const [submittedAns, setSubmittedAns] = useState('');
  const [checkResult, setCheckResult] = useState(null);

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
      const editMap = {};
      qs.forEach((q) => {
        editMap[q.id] = q.ground_truth?.reference_answer || q.expected_answer;
      });
      setManualEdits(editMap);
      if (qs.length > 0 && !qs.some((q) => q.id === checkQid)) {
        setCheckQid(qs[0].id);
      }
    } catch (err) {
      notify('error', err.message);
    }
  };

  useEffect(() => {
    if (imageId) loadQuestions(imageId);
  }, [imageId]);

  const currentImage = images.find((i) => i.id === imageId);

  const handleRunEngine = async () => {
    if (!imageId) return;
    setVerifying(true);
    try {
      const updated = await api.verifyAnswers({ image_id: imageId });
      setQuestions(updated);
      notify('success', `Independent verification engine evaluated ${updated.length} question(s).`);
    } catch (err) {
      notify('error', err.message);
    } finally {
      setVerifying(false);
    }
  };

  const handleManualApprove = async (questionId) => {
    try {
      const refAns = manualEdits[questionId] ?? '';
      await api.manualVerifyAnswer({
        question_id: questionId,
        reference_answer: refAns,
        approve: true,
        notes: 'Manually reviewed and verified via Answer Verification console.',
      });
      await loadQuestions(imageId);
      notify('success', `Verified ground truth for ${questionId}.`);
    } catch (err) {
      notify('error', err.message);
    }
  };

  const handleCheckAnswer = async (e) => {
    e.preventDefault();
    if (!checkQid) return;
    try {
      const res = await api.checkAnswer({
        question_id: checkQid,
        submitted_answer: submittedAns,
      });
      setCheckResult(res);
    } catch (err) {
      notify('error', err.message);
    }
  };

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 18, flexWrap: 'wrap', gap: 12 }}>
        <div>
          <h2 style={{ margin: 0, fontSize: '1.35rem' }}>Independent Answer Verification Engine</h2>
          <p style={{ margin: '4px 0 0', color: 'var(--text-muted)', fontSize: '0.88rem' }}>
            Programmatically recomputes ground truth from structured datasets—or enables manual review for user uploads.
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10 }}>
          <button type="button" className="btn btn-primary btn-sm" onClick={handleRunEngine} disabled={verifying || !imageId || questions.length === 0}>
            {verifying ? <RefreshCw size={15} className="spin" /> : <ShieldCheck size={15} />}
            Run Programmatic Verifier
          </button>
          <button type="button" className="btn btn-secondary btn-sm" onClick={() => onNavigate('evaluate')} disabled={!imageId}>
            <Cpu size={15} /> Proceed to Model Evaluation
          </button>
        </div>
      </div>

      <div className="grid-2" style={{ marginBottom: 20, alignItems: 'start' }}>
        <div className="card">
          <div className="form-group">
            <label className="form-label">Select Visual Task</label>
            <select
              className="select"
              value={imageId}
              onChange={(e) => {
                setImageId(e.target.value);
                onSelectImage(e.target.value);
              }}
            >
              {images.map((img) => (
                <option key={img.id} value={img.id}>
                  {img.title || img.filename} ({formatLabel(img.category)} · {img.source_mode})
                </option>
              ))}
            </select>
          </div>
          {currentImage && (
            <div style={{ background: '#fff', borderRadius: 12, padding: 10, border: '1px solid var(--border-color)', textAlign: 'center' }}>
              <img src={assetUrl(currentImage.image_url)} alt={currentImage.title} style={{ maxWidth: '100%', maxHeight: 260 }} />
            </div>
          )}
        </div>

        <form className="card" onSubmit={handleCheckAnswer}>
          <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <FlaskConical size={17} /> Interactive Answer Tester
          </h3>
          <p className="card-sub">Test a candidate user or model answer against verified ground truth with numerical tolerance</p>
          <div className="form-group">
            <label className="form-label">Question</label>
            <select className="select" value={checkQid} onChange={(e) => setCheckQid(e.target.value)}>
              {questions.map((q) => (
                <option key={q.id} value={q.id}>
                  {q.id}: {q.question_text.slice(0, 72)}
                </option>
              ))}
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Candidate Answer</label>
            <input
              className="input"
              required
              placeholder="Enter numerical or text answer to verify..."
              value={submittedAns}
              onChange={(e) => setSubmittedAns(e.target.value)}
            />
          </div>
          <button type="submit" className="btn btn-secondary btn-sm" disabled={!checkQid}>
            Verify Candidate Answer
          </button>

          {checkResult && (
            <div
              style={{
                marginTop: 14,
                padding: 12,
                borderRadius: 10,
                background: checkResult.is_correct ? 'var(--success-soft)' : 'var(--danger-soft)',
                border: `1px solid ${checkResult.is_correct ? 'rgba(16,185,129,0.35)' : 'rgba(239,68,68,0.35)'}`,
                fontSize: '0.84rem',
              }}
            >
              <div style={{ fontWeight: 700, marginBottom: 4 }}>
                {checkResult.is_correct ? 'PASS — Answer Accepted' : 'FAIL — Answer Mismatch'} ({checkResult.accuracy_score}%)
              </div>
              <div>Reference Answer: <strong className="mono">{checkResult.reference_answer}</strong></div>
              <div style={{ marginTop: 4 }}>{checkResult.explanation}</div>
              {checkResult.error_analysis && <div style={{ marginTop: 4, fontWeight: 500 }}>{checkResult.error_analysis}</div>}
            </div>
          )}
        </form>
      </div>

      <div className="card">
        <h3 className="card-title">Verification Records &amp; Manual Review ({questions.length})</h3>
        <p className="card-sub">
          {currentImage?.source_mode === 'uploaded'
            ? 'Uploaded image: review and approve each reference answer manually before benchmarking models.'
            : 'Synthetic image: Python engine computes answers directly from stored structured source data.'}
        </p>

        {questions.length === 0 ? (
          <div className="empty-state">No questions found for this image. Generate questions first.</div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {questions.map((q) => {
              const ver = q.latest_verification;
              const gt = q.ground_truth;
              const isUploaded = currentImage?.source_mode === 'uploaded' || q.source_type !== 'structured_synthetic';
              return (
                <div key={q.id} style={{ padding: 14, borderRadius: 12, border: '1px solid var(--border-color)', background: 'var(--bg-surface-alt)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12, flexWrap: 'wrap', marginBottom: 8 }}>
                    <div style={{ fontWeight: 600, fontSize: '0.92rem' }}>{q.question_text}</div>
                    <div style={{ display: 'flex', gap: 6 }}>
                      <StatusBadge status={q.reasoning_type} />
                      <StatusBadge status={ver?.validation_status || (gt?.is_verified ? 'verified' : 'pending_manual_review')} />
                    </div>
                  </div>

                  <div style={{ display: 'flex', gap: 18, flexWrap: 'wrap', fontSize: '0.84rem', marginBottom: 8 }}>
                    <span>Expected: <strong className="mono">{q.expected_answer}</strong></span>
                    <span>Reference GT: <strong className="mono">{gt?.reference_answer || '—'}</strong></span>
                    <span>Source: <span className="mono">{gt?.verification_source || 'unverified'}</span></span>
                  </div>

                  {ver?.explanation && (
                    <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', marginBottom: ver.error_details ? 6 : 0 }}>
                      <strong>Derivation:</strong> {ver.explanation}
                    </div>
                  )}

                  {ver?.error_details && (
                    <div style={{ fontSize: '0.82rem', color: 'var(--warning)', display: 'flex', alignItems: 'center', gap: 6 }}>
                      <AlertTriangle size={14} /> {ver.error_details}
                    </div>
                  )}

                  {isUploaded && (
                    <div style={{ display: 'flex', gap: 8, marginTop: 10, alignItems: 'center', flexWrap: 'wrap' }}>
                      <input
                        className="input"
                        style={{ maxWidth: 280 }}
                        value={manualEdits[q.id] ?? ''}
                        onChange={(e) => setManualEdits((prev) => ({ ...prev, [q.id]: e.target.value }))}
                        placeholder="Verified reference answer"
                      />
                      <button type="button" className="btn btn-primary btn-sm" onClick={() => handleManualApprove(q.id)}>
                        <CheckCircle2 size={14} /> Approve Ground Truth
                      </button>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
