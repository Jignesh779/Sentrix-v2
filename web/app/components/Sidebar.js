export default function Sidebar({ connected }) {
  return (
    <aside className="sidebar glass-panel">
      <div className="brand">
        <div className="brand-icon"></div>
        Sentrix v2
      </div>

      {/* Connection Status */}
      <div style={{
        display: 'flex', alignItems: 'center', gap: '8px',
        padding: '8px 16px', marginBottom: '24px',
        borderRadius: '8px',
        background: connected ? 'rgba(16, 185, 129, 0.1)' : 'rgba(239, 68, 68, 0.1)',
        border: `1px solid ${connected ? 'rgba(16, 185, 129, 0.3)' : 'rgba(239, 68, 68, 0.3)'}`,
      }}>
        <div style={{
          width: '8px', height: '8px', borderRadius: '50%',
          background: connected ? '#10b981' : '#ef4444',
          boxShadow: connected ? '0 0 8px rgba(16,185,129,0.6)' : '0 0 8px rgba(239,68,68,0.6)',
          animation: connected ? 'none' : 'pulse 1.5s infinite',
        }}></div>
        <span style={{ fontSize: '12px', color: connected ? '#10b981' : '#ef4444', fontWeight: 500 }}>
          {connected ? 'LIVE — Connected' : 'Connecting...'}
        </span>
      </div>
      
      <ul className="nav-menu">
        <li className="nav-item active">
          <span style={{ fontSize: '20px' }}>🌍</span> Live Map
        </li>
        <li className="nav-item">
          <span style={{ fontSize: '20px' }}>🚨</span> Emergency Alerts
        </li>
        <li className="nav-item">
          <span style={{ fontSize: '20px' }}>🚓</span> Dispatch Units
        </li>
        <li className="nav-item">
          <span style={{ fontSize: '20px' }}>📄</span> E-FIR Records
        </li>
        <li className="nav-item">
          <span style={{ fontSize: '20px' }}>📊</span> Analytics
        </li>
        <li className="nav-item">
          <span style={{ fontSize: '20px' }}>⚙️</span> Settings
        </li>
      </ul>

      {/* Footer */}
      <div style={{ marginTop: 'auto', padding: '16px 0', borderTop: '1px solid var(--border-glass)' }}>
        <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Sentrix v2.0.0</div>
        <div style={{ fontSize: '11px', color: 'var(--text-muted)', opacity: 0.6, marginTop: '4px' }}>SIH 2025 · MoDoNER</div>
      </div>
    </aside>
  );
}
