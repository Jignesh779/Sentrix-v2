export default function StatCards({ touristsCount, sosCount, connected }) {
  return (
    <div className="top-stats">
      <div className="stat-card glass-panel">
        <div className="stat-label">Active Tourists</div>
        <div className="stat-value safe">{touristsCount}</div>
      </div>
      
      <div className="stat-card glass-panel" style={sosCount > 0 ? { 
        animation: 'sosFlash 1.5s infinite',
        border: '1px solid rgba(239, 68, 68, 0.5)' 
      } : {}}>
        <div className="stat-label">Active SOS Alerts</div>
        <div className="stat-value danger">{sosCount}</div>
      </div>
      
      <div className="stat-card glass-panel">
        <div className="stat-label">System Status</div>
        <div className="stat-value" style={{ 
          color: connected ? '#10b981' : '#f59e0b', 
          fontSize: '24px' 
        }}>
          {connected ? '● LIVE' : '● OFFLINE'}
        </div>
      </div>
    </div>
  );
}
