export default function SOSFeed({ alerts }) {
  return (
    <aside className="right-panel glass-panel">
      <div className="panel-header">
        <div className="panel-title">
          <div className="pulse-indicator"></div>
          Emergency Feed
        </div>
        <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
          {alerts.length} alert{alerts.length !== 1 ? 's' : ''}
        </div>
      </div>
      
      <div className="sos-list">
        {alerts.length === 0 ? (
          <div style={{ 
            color: 'var(--text-muted)', textAlign: 'center', marginTop: '40px',
            display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '12px' 
          }}>
            <span style={{ fontSize: '48px', opacity: 0.3 }}>🛡️</span>
            <span>No active emergencies</span>
            <span style={{ fontSize: '12px', opacity: 0.5 }}>All tourists are safe</span>
          </div>
        ) : (
          alerts.map((alert, index) => (
            <div key={alert.id || index} className="sos-card" style={{
              animationDelay: `${index * 0.1}s`
            }}>
              <div className="sos-card-header">
                <span className="tourist-id">🚨 {alert.touristId}</span>
                <span className="time-ago">{alert.time}</span>
              </div>
              
              {/* SOS Type Badge */}
              {alert.sosType && (
                <div style={{
                  display: 'inline-block', padding: '2px 8px', marginBottom: '8px',
                  borderRadius: '4px', fontSize: '11px', fontWeight: 600,
                  textTransform: 'uppercase', letterSpacing: '0.05em',
                  background: 'rgba(239, 68, 68, 0.2)', color: '#fca5a5',
                }}>
                  {alert.sosType}
                </div>
              )}

              <div className="sos-location">
                📍 {alert.lat.toFixed(4)}, {alert.lng.toFixed(4)}
              </div>

              {/* Risk Score Bar */}
              {alert.riskScore && (
                <div style={{ marginBottom: '12px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '11px', marginBottom: '4px' }}>
                    <span style={{ color: 'var(--text-muted)' }}>Risk Score</span>
                    <span style={{ color: '#fca5a5', fontWeight: 600 }}>{alert.riskScore}%</span>
                  </div>
                  <div style={{ height: '4px', background: 'rgba(255,255,255,0.1)', borderRadius: '2px' }}>
                    <div style={{
                      height: '100%', borderRadius: '2px', transition: 'width 0.5s ease',
                      width: `${alert.riskScore}%`,
                      background: alert.riskScore >= 75 ? '#ef4444' : alert.riskScore >= 50 ? '#f59e0b' : '#10b981',
                    }}></div>
                  </div>
                </div>
              )}

              {/* Nearest Unit */}
              {alert.nearestUnit && (
                <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '12px' }}>
                  🚓 Nearest: {alert.nearestUnit}
                </div>
              )}

              {/* Battery Warning */}
              {alert.battery && alert.battery < 20 && (
                <div style={{ fontSize: '12px', color: '#f59e0b', marginBottom: '8px' }}>
                  🔋 Critical Battery: {alert.battery}%
                </div>
              )}

              <button className="btn-dispatch">
                DISPATCH UNIT
              </button>
            </div>
          ))
        )}
      </div>
    </aside>
  );
}
