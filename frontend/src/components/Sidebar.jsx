import React from 'react';
import {
  LayoutDashboard,
  Sparkles,
  Images,
  Upload,
  HelpCircle,
  ShieldCheck,
  Cpu,
  BarChart3,
  Settings,
  Sun,
  Moon,
  Layers,
} from 'lucide-react';

export const NAV_ITEMS = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'generate', label: 'Generate Images', icon: Sparkles },
  { id: 'library', label: 'Image Library', icon: Images },
  { id: 'upload', label: 'Upload Images', icon: Upload },
  { id: 'questions', label: 'Question Generator', icon: HelpCircle },
  { id: 'verify', label: 'Answer Verification', icon: ShieldCheck },
  { id: 'evaluate', label: 'Model Evaluation', icon: Cpu },
  { id: 'results', label: 'Results & Reports', icon: BarChart3 },
  { id: 'settings', label: 'Settings', icon: Settings },
];

export default function Sidebar({
  activePage,
  onNavigate,
  theme,
  onToggleTheme,
  geminiConfigured,
  mobileOpen,
  onCloseMobile,
}) {
  return (
    <aside className={`sidebar ${mobileOpen ? 'open' : ''}`}>
      <div className="sidebar-brand">
        <div className="brand-logo">
          <Layers size={20} />
        </div>
        <div>
          <div className="brand-title">Visual Task Factory</div>
          <div className="brand-sub">Reasoning Benchmark</div>
        </div>
      </div>

      <nav className="sidebar-nav">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const isActive = activePage === item.id;
          return (
            <button
              key={item.id}
              type="button"
              className={`nav-item ${isActive ? 'active' : ''}`}
              onClick={() => {
                onNavigate(item.id);
                onCloseMobile?.();
              }}
            >
              <Icon size={17} />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>

      <div className="sidebar-footer">
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            fontSize: '0.76rem',
            padding: '8px 10px',
            borderRadius: '9px',
            background: 'rgba(255,255,255,0.05)',
          }}
        >
          <span style={{ color: '#94a3b8' }}>Gemini API</span>
          <span
            style={{
              color: geminiConfigured ? '#34d399' : '#fbbf24',
              fontWeight: 600,
            }}
          >
            {geminiConfigured ? 'Connected' : 'Not Set'}
          </span>
        </div>

        <button
          type="button"
          className="nav-item"
          style={{ justifyContent: 'space-between', background: 'rgba(255,255,255,0.04)' }}
          onClick={onToggleTheme}
        >
          <span style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            {theme === 'dark' ? <Sun size={16} /> : <Moon size={16} />}
            {theme === 'dark' ? 'Light Mode' : 'Dark Mode'}
          </span>
          <span style={{ fontSize: '0.72rem', color: '#94a3b8' }}>Theme</span>
        </button>
      </div>
    </aside>
  );
}
