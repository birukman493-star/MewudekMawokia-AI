import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import * as api from '../services/api';
import ThemeToggle from './ThemeToggle';

export default function DashboardLayout({ role, eyebrow }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    api.getDashboard(role)
      .then(setData)
      .catch((err) => setError(err.message));
  }, [role]);

  const handleLogout = () => {
    logout();
    navigate('/login', { replace: true });
  };

  return (
    <main className="dash">
      <header className="dash-header">
        <div>
          <p className="eyebrow">{eyebrow}</p>
          <h2>Welcome, {user.full_name}</h2>
        </div>
        <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
          <ThemeToggle />
          <button className="btn btn-sm" onClick={handleLogout}>Log out</button>
        </div>
      </header>

      {error && <p className="form-error">{error}</p>}

      {data && role === 'admin' && (
        <div className="stats-grid">
          <div className="glass">
            <span className="stat-label">Total users</span>
            <div className="stat-n">{data.total_users}</div>
          </div>
          {Object.entries(data.users_by_role).map(([r, n]) => (
            <div className="glass" key={r}>
              <span className="stat-label">{r}s</span>
              <div className="stat-n">{n}</div>
            </div>
          ))}
        </div>
      )}

      {data && role !== 'admin' && (
        <div className="glass">
          <p className="center-note" style={{ padding: 0 }}>{data.message}</p>
        </div>
      )}
    </main>
  );
}