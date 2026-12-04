import React, { useState } from 'react';
import { Sparkles, Download, RefreshCw, HelpCircle, Sliders, FileSpreadsheet } from 'lucide-react';
import { api, assetUrl } from '../api/client';
import { StatusBadge, formatLabel } from '../components/StatusBadge';

const CATEGORY_OPTIONS = [
  {
    value: 'bar_chart',
    label: 'Bar Chart',
    subtypes: ['simple', 'multiple', 'horizontal', 'grouped', 'stacked'],
  },
  {
    value: 'pie_chart',
    label: 'Pie Chart',
    subtypes: ['basic', 'multi_category', 'percentage'],
  },
  {
    value: 'line_graph',
    label: 'Line Graph',
    subtypes: ['single_line', 'multi_line'],
  },
  {
    value: 'data_table',
    label: 'Data Table',
    subtypes: ['numerical', 'comparison', 'sales', 'student_performance', 'missing_values'],
  },
  {
    value: 'flowchart',
    label: 'Flowchart',
    subtypes: ['process', 'decision'],
  },
];

export default function GenerateImages({ onNavigate, onSelectImage, notify }) {
  const [mode, setMode] = useState('auto'); // 'auto' | 'custom'
  const [category, setCategory] = useState('bar_chart');
  const [subtype, setSubtype] = useState('');
  const [count, setCount] = useState(2);
  const [difficulty, setDifficulty] = useState('medium');
  const [randomize, setRandomize] = useState(true);
  const [autoQuestions, setAutoQuestions] = useState(true);

  // Custom chart data fields
  const [customTitle, setCustomTitle] = useState('Quarterly AI Benchmark Scores');
  const [customXLabel, setCustomXLabel] = useState('Quarter');
  const [customYLabel, setCustomYLabel] = useState('Score');
  const [customUnit, setCustomUnit] = useState('pts');
  const [customCategories, setCustomCategories] = useState('Q1, Q2, Q3, Q4');
  const [customSeries1Name, setCustomSeries1Name] = useState('Model Alpha');
  const [customSeries1Vals, setCustomSeries1Vals] = useState('72, 84, 79, 91');
  const [customSeries2Name, setCustomSeries2Name] = useState('Model Beta');
  const [customSeries2Vals, setCustomSeries2Vals] = useState('');
  const [customTableHeaders, setCustomTableHeaders] = useState('Model, Accuracy %, Latency ms, Cost $');
  const [customTableRows, setCustomTableRows] = useState('Alpha, 91.2, 120, 1.2\nBeta, 87.5, 95, 0.8\nGamma, 94.0, 210, 2.4');

  const [generating, setGenerating] = useState(false);
  const [results, setResults] = useState([]);
  const [detailData, setDetailData] = useState(null);

  const selectedCatObj = CATEGORY_OPTIONS.find((c) => c.value === category) || CATEGORY_OPTIONS[0];

  const buildCustomPayload = () => {
    if (mode !== 'custom') return null;
    if (category === 'bar_chart') {
      const cats = customCategories.split(',').map((s) => s.trim()).filter(Boolean);
      const v1 = customSeries1Vals.split(',').map((s) => Number(s.trim()));
      const series = [{ name: customSeries1Name || 'Series 1', values: v1 }];
      if (customSeries2Vals.trim()) {
        series.push({
          name: customSeries2Name || 'Series 2',
          values: customSeries2Vals.split(',').map((s) => Number(s.trim())),
        });
      }
      return {
        title: customTitle,
        x_label: customXLabel,
        y_label: customYLabel,
        unit: customUnit,
        categories: cats,
        series,
      };
    }
    if (category === 'pie_chart') {
      return {
        title: customTitle,
        unit: customUnit,
        categories: customCategories.split(',').map((s) => s.trim()).filter(Boolean),
        values: customSeries1Vals.split(',').map((s) => Number(s.trim())),
      };
    }
    if (category === 'line_graph') {
      const xVals = customCategories.split(',').map((s) => s.trim()).filter(Boolean);
      const series = [{ name: customSeries1Name || 'Series 1', values: customSeries1Vals.split(',').map((s) => Number(s.trim())) }];
      if (customSeries2Vals.trim()) {
        series.push({
          name: customSeries2Name || 'Series 2',
          values: customSeries2Vals.split(',').map((s) => Number(s.trim())),
        });
      }
      return {
        title: customTitle,
        x_label: customXLabel,
        y_label: customYLabel,
        unit: customUnit,
        x_values: xVals,
        series,
      };
    }
    if (category === 'data_table') {
      const headers = customTableHeaders.split(',').map((s) => s.trim()).filter(Boolean);
      const rows = customTableRows
        .split('\n')
        .map((ln) => ln.trim())
        .filter(Boolean)
        .map((ln) => ln.split(',').map((cell) => cell.trim()));
      return { title: customTitle, headers, rows };
    }
    return { title: customTitle };
  };

  const handleGenerate = async (e) => {
    e.preventDefault();
    setGenerating(true);
    try {
      const payload = {
        category,
        count: mode === 'custom' ? 1 : Number(count),
        difficulty,
        subtype: subtype || null,
        randomize,
        auto_generate_questions: autoQuestions,
        custom_data: buildCustomPayload(),
      };
      const created = await api.generateImages(payload);
      setResults(created);
      if (created.length > 0) {
        const detail = await api.getImageDetail(created[0].id);
        setDetailData(detail);
      }
      notify(
        'success',
        `Generated ${created.length} ${formatLabel(category)} image(s)${autoQuestions ? ' with verified questions' : ''}.`
      );
    } catch (err) {
      notify('error', `Generation failed: ${err.message}`);
    } finally {
      setGenerating(false);
    }
  };

  const inspectItem = async (img) => {
    try {
      const detail = await api.getImageDetail(img.id);
      setDetailData(detail);
    } catch (err) {
      notify('error', err.message);
    }
  };

  return (
    <div>
      <div style={{ marginBottom: 18 }}>
        <h2 style={{ margin: 0, fontSize: '1.35rem' }}>Synthetic Visual Task Generator</h2>
        <p style={{ margin: '4px 0 0', color: 'var(--text-muted)', fontSize: '0.88rem' }}>
          Generate synthetic benchmark images with structured ground-truth datasets, or supply custom chart data.
        </p>
      </div>

      <div className="grid-2" style={{ alignItems: 'start' }}>
        <form className="card" onSubmit={handleGenerate}>
          <div style={{ display: 'flex', gap: 8, marginBottom: 16 }}>
            <button
              type="button"
              className={`btn btn-sm ${mode === 'auto' ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => setMode('auto')}
            >
              <Sliders size={14} /> Auto-Randomized
            </button>
            <button
              type="button"
              className={`btn btn-sm ${mode === 'custom' ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => setMode('custom')}
            >
              <FileSpreadsheet size={14} /> Custom Data Builder
            </button>
          </div>

          <div className="form-group">
            <label className="form-label">Visual Category</label>
            <select
              className="select"
              value={category}
              onChange={(e) => {
                setCategory(e.target.value);
                setSubtype('');
              }}
            >
              {CATEGORY_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div className="grid-2" style={{ gap: 12 }}>
            <div className="form-group">
              <label className="form-label">Subtype / Style</label>
              <select className="select" value={subtype} onChange={(e) => setSubtype(e.target.value)}>
                <option value="">Auto (based on difficulty)</option>
                {selectedCatObj.subtypes.map((st) => (
                  <option key={st} value={st}>
                    {formatLabel(st)}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label className="form-label">Difficulty Level</label>
              <select className="select" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
              </select>
            </div>
          </div>

          {mode === 'auto' ? (
            <div className="grid-2" style={{ gap: 12 }}>
              <div className="form-group">
                <label className="form-label">Number of Images (1–20)</label>
                <input
                  type="number"
                  min={1}
                  max={20}
                  className="input"
                  value={count}
                  onChange={(e) => setCount(e.target.value)}
                />
              </div>
              <div className="form-group" style={{ justifyContent: 'flex-end' }}>
                <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: '0.85rem', cursor: 'pointer', paddingBottom: 8 }}>
                  <input
                    type="checkbox"
                    checked={randomize}
                    onChange={(e) => setRandomize(e.target.checked)}
                  />
                  Randomize Data & Palette
                </label>
              </div>
            </div>
          ) : (
            <div style={{ padding: 14, borderRadius: 12, background: 'var(--bg-surface-alt)', border: '1px solid var(--border-color)', marginBottom: 14 }}>
              <div className="form-group">
                <label className="form-label">Chart Title</label>
                <input className="input" value={customTitle} onChange={(e) => setCustomTitle(e.target.value)} />
              </div>

              {(category === 'bar_chart' || category === 'line_graph' || category === 'pie_chart') && (
                <>
                  {category !== 'pie_chart' && (
                    <div className="grid-2" style={{ gap: 10 }}>
                      <div className="form-group">
                        <label className="form-label">X-Axis Label</label>
                        <input className="input" value={customXLabel} onChange={(e) => setCustomXLabel(e.target.value)} />
                      </div>
                      <div className="form-group">
                        <label className="form-label">Y-Axis Label</label>
                        <input className="input" value={customYLabel} onChange={(e) => setCustomYLabel(e.target.value)} />
                      </div>
                    </div>
                  )}
                  <div className="grid-2" style={{ gap: 10 }}>
                    <div className="form-group">
                      <label className="form-label">Categories / X-Labels (comma-separated)</label>
                      <input className="input" value={customCategories} onChange={(e) => setCustomCategories(e.target.value)} />
                    </div>
                    <div className="form-group">
                      <label className="form-label">Unit</label>
                      <input className="input" value={customUnit} onChange={(e) => setCustomUnit(e.target.value)} />
                    </div>
                  </div>
                  <div className="grid-2" style={{ gap: 10 }}>
                    <div className="form-group">
                      <label className="form-label">{category === 'pie_chart' ? 'Slice Values (comma-separated)' : 'Series 1 Name'}</label>
                      {category === 'pie_chart' ? (
                        <input className="input" value={customSeries1Vals} onChange={(e) => setCustomSeries1Vals(e.target.value)} />
                      ) : (
                        <input className="input" value={customSeries1Name} onChange={(e) => setCustomSeries1Name(e.target.value)} />
                      )}
                    </div>
                    {category !== 'pie_chart' && (
                      <div className="form-group">
                        <label className="form-label">Series 1 Values (comma-separated)</label>
                        <input className="input" value={customSeries1Vals} onChange={(e) => setCustomSeries1Vals(e.target.value)} />
                      </div>
                    )}
                  </div>
                  {category !== 'pie_chart' && (
                    <div className="grid-2" style={{ gap: 10 }}>
                      <div className="form-group">
                        <label className="form-label">Series 2 Name (optional)</label>
                        <input className="input" value={customSeries2Name} onChange={(e) => setCustomSeries2Name(e.target.value)} />
                      </div>
                      <div className="form-group">
                        <label className="form-label">Series 2 Values (optional)</label>
                        <input
                          className="input"
                          placeholder="e.g. 68, 79, 85, 88"
                          value={customSeries2Vals}
                          onChange={(e) => setCustomSeries2Vals(e.target.value)}
                        />
                      </div>
                    </div>
                  )}
                </>
              )}

              {category === 'data_table' && (
                <>
                  <div className="form-group">
                    <label className="form-label">Column Headers (comma-separated)</label>
                    <input className="input" value={customTableHeaders} onChange={(e) => setCustomTableHeaders(e.target.value)} />
                  </div>
                  <div className="form-group">
                    <label className="form-label">Rows (one row per line, comma-separated)</label>
                    <textarea className="textarea" rows={4} value={customTableRows} onChange={(e) => setCustomTableRows(e.target.value)} />
                  </div>
                </>
              )}
            </div>
          )}

          <div className="form-group">
            <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: '0.85rem', cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={autoQuestions}
                onChange={(e) => setAutoQuestions(e.target.checked)}
              />
              Auto-generate &amp; verify ground-truth questions immediately
            </label>
          </div>

          <button type="submit" className="btn btn-primary" style={{ width: '100%' }} disabled={generating}>
            {generating ? <RefreshCw size={16} className="spin" /> : <Sparkles size={16} />}
            {generating ? 'Generating Visual Tasks...' : 'Generate Visual Image(s)'}
          </button>
        </form>

        <div className="card">
          <h3 className="card-title">Generated Preview &amp; Structured Data</h3>
          <p className="card-sub">Preview rendered PNG output and its underlying ground-truth JSON</p>

          {results.length === 0 ? (
            <div className="empty-state">
              Configure your visual parameters on the left and click <strong>Generate Visual Image(s)</strong>.
            </div>
          ) : (
            <div>
              {results.length > 1 && (
                <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 14 }}>
                  {results.map((r, idx) => (
                    <button
                      key={r.id}
                      type="button"
                      className={`btn btn-sm ${detailData?.id === r.id ? 'btn-primary' : 'btn-secondary'}`}
                      onClick={() => inspectItem(r)}
                    >
                      #{idx + 1} · {r.subtype}
                    </button>
                  ))}
                </div>
              )}

              {detailData && (
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10, flexWrap: 'wrap', gap: 8 }}>
                    <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                      <StatusBadge status={detailData.category} />
                      <StatusBadge status={detailData.subtype} />
                      <StatusBadge status={detailData.difficulty} />
                    </div>
                    <div style={{ display: 'flex', gap: 8 }}>
                      <a
                        href={assetUrl(detailData.image_url)}
                        download={detailData.filename}
                        className="btn btn-secondary btn-sm"
                      >
                        <Download size={14} /> Download PNG
                      </a>
                      <button
                        type="button"
                        className="btn btn-primary btn-sm"
                        onClick={() => {
                          onSelectImage(detailData.id);
                          onNavigate('questions');
                        }}
                      >
                        <HelpCircle size={14} /> Questions ({detailData.question_count})
                      </button>
                    </div>
                  </div>

                  <div
                    style={{
                      background: '#ffffff',
                      borderRadius: 12,
                      padding: 12,
                      border: '1px solid var(--border-color)',
                      textAlign: 'center',
                      marginBottom: 14,
                    }}
                  >
                    <img
                      src={assetUrl(detailData.image_url)}
                      alt={detailData.title}
                      style={{ maxWidth: '100%', maxHeight: 380, borderRadius: 8 }}
                    />
                  </div>

                  {detailData.source_dataset && (
                    <div>
                      <div style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: 6 }}>
                        Stored Structured Source Dataset (<span className="mono">{detailData.id}</span>)
                      </div>
                      <pre
                        className="mono"
                        style={{
                          margin: 0,
                          padding: 12,
                          borderRadius: 10,
                          background: 'var(--bg-surface-alt)',
                          border: '1px solid var(--border-color)',
                          fontSize: '0.76rem',
                          maxHeight: 200,
                          overflow: 'auto',
                        }}
                      >
                        {JSON.stringify(detailData.source_dataset.structured_data, null, 2)}
                      </pre>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
