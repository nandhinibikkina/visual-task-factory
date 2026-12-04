import React, { useCallback, useEffect, useState } from 'react';
import { Menu } from 'lucide-react';
import Sidebar, { NAV_ITEMS } from './components/Sidebar';
import ToastContainer from './components/Toast';
import { api } from './api/client';
import Dashboard from './pages/Dashboard';
import GenerateImages from './pages/GenerateImages';
import ImageLibrary from './pages/ImageLibrary';
import UploadImages from './pages/UploadImages';
import QuestionGenerator from './pages/QuestionGenerator';
import AnswerVerification from './pages/AnswerVerification';
import ModelEvaluation from './pages/ModelEvaluation';
import ResultsReports from './pages/ResultsReports';
import Settings from './pages/Settings';

export default function App() {
  const [activePage, setActivePage] = useState('dashboard');
  const [theme, setTheme] = useState(() => localStorage.getItem('vtf_theme') || 'dark');
  const [selectedImageId, setSelectedImageId] = useState('');
  const [geminiConfigured, setGeminiConfigured] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [toasts, setToasts] = useState([]);

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('vtf_theme', theme);
  }, [theme]);

  useEffect(() => {
    api.getProviderStatus('gemini')
      .then((res) => setGeminiConfigured(Boolean(res.configured)))
      .catch(() => setGeminiConfigured(false));
  }, []);

  const notify = useCallback((type, message) => {
    const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
    setToasts((prev) => [...prev, { id, type, message }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 5200);
  }, []);

  const dismissToast = useCallback((id) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const currentNav = NAV_ITEMS.find((n) => n.id === activePage);

  const renderPage = () => {
    switch (activePage) {
      case 'dashboard':
        return <Dashboard onNavigate={setActivePage} notify={notify} />;
      case 'generate':
        return (
          <GenerateImages
            onNavigate={setActivePage}
            onSelectImage={setSelectedImageId}
            notify={notify}
          />
        );
      case 'library':
        return (
          <ImageLibrary
            onNavigate={setActivePage}
            onSelectImage={setSelectedImageId}
            notify={notify}
          />
        );
      case 'upload':
        return (
          <UploadImages
            onNavigate={setActivePage}
            onSelectImage={setSelectedImageId}
            notify={notify}
          />
        );
      case 'questions':
        return (
          <QuestionGenerator
            selectedImageId={selectedImageId}
            onSelectImage={setSelectedImageId}
            onNavigate={setActivePage}
            notify={notify}
          />
        );
      case 'verify':
        return (
          <AnswerVerification
            selectedImageId={selectedImageId}
            onSelectImage={setSelectedImageId}
            onNavigate={setActivePage}
            notify={notify}
          />
        );
      case 'evaluate':
        return (
          <ModelEvaluation
            selectedImageId={selectedImageId}
            onSelectImage={setSelectedImageId}
            onNavigate={setActivePage}
            notify={notify}
          />
        );
      case 'results':
        return <ResultsReports notify={notify} />;
      case 'settings':
        return <Settings onProviderStatusChange={setGeminiConfigured} notify={notify} />;
      default:
        return <Dashboard onNavigate={setActivePage} notify={notify} />;
    }
  };

  return (
    <div className="app-shell">
      <Sidebar
        activePage={activePage}
        onNavigate={setActivePage}
        theme={theme}
        onToggleTheme={() => setTheme((prev) => (prev === 'dark' ? 'light' : 'dark'))}
        geminiConfigured={geminiConfigured}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />

      <div className="main-area">
        <header className="topbar">
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => setMobileOpen((o) => !o)}
              aria-label="Toggle Navigation"
            >
              <Menu size={16} />
            </button>
            <div>
              <div style={{ fontWeight: 700, fontSize: '0.96rem' }}>
                {currentNav?.label || 'Visual Task Factory'}
              </div>
              <div style={{ fontSize: '0.74rem', color: 'var(--text-muted)' }}>
                Innodata Frontier AI Hackathon 2026 · Track 2
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            {selectedImageId && (
              <span className="badge badge-info mono">Active: {selectedImageId}</span>
            )}
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => setActivePage('settings')}
            >
              {geminiConfigured ? 'Gemini Ready' : 'Configure Gemini Key'}
            </button>
          </div>
        </header>

        <main className="page-content">{renderPage()}</main>
      </div>

      <ToastContainer toasts={toasts} onDismiss={dismissToast} />
    </div>
  );
}
