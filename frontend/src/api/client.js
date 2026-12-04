const API_BASE = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '');

export function assetUrl(path) {
  if (!path) return '';
  if (path.startsWith('http://') || path.startsWith('https://')) return path;
  return `${API_BASE}${path}`;
}

async function request(path, options = {}) {
  const url = `${API_BASE}${path}`;
  const isFormData = options.body instanceof FormData;
  const headers = isFormData
    ? options.headers || {}
    : { 'Content-Type': 'application/json', ...(options.headers || {}) };

  const res = await fetch(url, { ...options, headers });
  const text = await res.text();
  let data = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = text;
    }
  }
  if (!res.ok) {
    const detail = (data && data.detail) || (typeof data === 'string' ? data : `HTTP ${res.status}`);
    throw new Error(detail);
  }
  return data;
}

export const api = {
  health: () => request('/api/health'),
  getDashboardStats: () => request('/api/dashboard-stats'),
  generateImages: (payload) =>
    request('/api/generate-images', { method: 'POST', body: JSON.stringify(payload) }),
  listImages: (params = {}) => {
    const qs = new URLSearchParams();
    if (params.category && params.category !== 'all') qs.set('category', params.category);
    if (params.source_mode && params.source_mode !== 'all') qs.set('source_mode', params.source_mode);
    if (params.difficulty && params.difficulty !== 'all') qs.set('difficulty', params.difficulty);
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request(`/api/images${suffix}`);
  },
  getImageDetail: (id) => request(`/api/images/${encodeURIComponent(id)}`),
  deleteImage: (id) => request(`/api/images/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  uploadImage: (formData) =>
    request('/api/upload-image', { method: 'POST', body: formData }),
  analyzeUploadedImage: (imageId, numQuestions = 4, providerName = 'gemini') =>
    request(
      `/api/images/${encodeURIComponent(imageId)}/analyze?num_questions=${numQuestions}&provider_name=${encodeURIComponent(providerName)}`,
      { method: 'POST' }
    ),
  generateQuestions: (payload) =>
    request('/api/generate-questions', { method: 'POST', body: JSON.stringify(payload) }),
  createManualQuestion: (payload) =>
    request('/api/questions/manual', { method: 'POST', body: JSON.stringify(payload) }),
  getQuestions: (imageId) => request(`/api/questions/${encodeURIComponent(imageId)}`),
  verifyAnswers: (payload) =>
    request('/api/verify-answers', { method: 'POST', body: JSON.stringify(payload) }),
  manualVerifyAnswer: (payload) =>
    request('/api/manual-verify-answer', { method: 'POST', body: JSON.stringify(payload) }),
  checkAnswer: (payload) =>
    request('/api/check-answer', { method: 'POST', body: JSON.stringify(payload) }),
  evaluateModel: (payload) =>
    request('/api/evaluate-model', { method: 'POST', body: JSON.stringify(payload) }),
  getEvaluationResults: (params = {}) => {
    const qs = new URLSearchParams();
    if (params.image_id) qs.set('image_id', params.image_id);
    if (params.category && params.category !== 'all') qs.set('category', params.category);
    if (params.model_name) qs.set('model_name', params.model_name);
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request(`/api/evaluation-results${suffix}`);
  },
  listProviders: () => request('/api/providers'),
  getProviderStatus: (provider = 'gemini') =>
    request(`/api/settings/provider?provider=${encodeURIComponent(provider)}`),
  updateProviderSettings: (payload) =>
    request('/api/settings/provider', { method: 'POST', body: JSON.stringify(payload) }),
  exportReportUrl: (format = 'csv', params = {}) => {
    const qs = new URLSearchParams({ format });
    if (params.category && params.category !== 'all') qs.set('category', params.category);
    if (params.model_name) qs.set('model_name', params.model_name);
    return `${API_BASE}/api/export-report?${qs.toString()}`;
  },
};
