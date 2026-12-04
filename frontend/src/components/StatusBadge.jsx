import React from 'react';

export function formatLabel(val) {
  if (!val) return '';
  return String(val)
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

export function StatusBadge({ status }) {
  const s = String(status || '').toLowerCase();
  let cls = 'badge-neutral';
  if (['verified', 'manually_verified', 'pass', 'true', 'connected', 'success'].includes(s)) {
    cls = 'badge-success';
  } else if (['pending_manual_review', 'corrected', 'medium', 'simulated'].includes(s)) {
    cls = 'badge-warning';
  } else if (['failed', 'fail', 'false', 'error', 'unverified'].includes(s)) {
    cls = 'badge-danger';
  } else if (['easy', 'synthetic', 'bar_chart', 'pie_chart', 'line_graph', 'data_table', 'flowchart'].includes(s)) {
    cls = 'badge-info';
  }
  return <span className={`badge ${cls}`}>{formatLabel(status)}</span>;
}
