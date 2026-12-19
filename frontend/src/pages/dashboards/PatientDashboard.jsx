import { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import * as api from '../../services/api';
import ThemeToggle from '../../components/ThemeToggle';

const POLL_MS = 2000;
const LANG_KEY = 'patient_language';
const LANGUAGES = ['Amharic', 'Afaan Oromo', 'English'];

// The database stores times in UTC without a timezone marker
function formatTime(value) {
  if (!value) return '—';
  const date = new Date(value.replace(' ', 'T') + 'Z');
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

export default function PatientDashboard() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const [status, setStatus] = useState(null);
  const [falls, setFalls] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [helpNote, setHelpNote] = useState('');
  const [language, setLanguage] = useState(
    () => localStorage.getItem(LANG_KEY) || 'Amharic'
  );

  const refresh = useCallback(async () => {
    try {
      const [liveStatus, history] = await Promise.all([
        api.getMonitorStatus(),
        api.getMyFalls(),
      ]);
      setStatus(liveStatus);
      setFalls(history);
    } catch (err) {
      setError(err.message);
    }
  }, []);

  useEffect(() => {
    refresh();
    const timer = setInterval(refresh, POLL_MS);
    return () => clearInterval(timer);
  }, [refresh]);

  const running = Boolean(status?.running);
  const fallActive = status?.fall_state === 'Fall Detected';

  const subtitle = running
    ? `Posture: ${status.posture} · Activity: ${status.activity}`
    : 'Camera is off';

  const toggleMonitoring = async () => {
    setBusy(true);
    setError('');
    try {
      if (running) {
        await api.stopMonitoring();
      } else {
        await api.startMonitoring();
      }
      await refresh();
    } catch (err) {
      setError(err.message);
      await refresh();
    } finally {
      setBusy(false);
    }
  };

  const changeLanguage = (e) => {
    setLanguage(e.target.value);
    localStorage.setItem(LANG_KEY, e.target.value);
  };

  const requestHelp = () => {
    setHelpNote('Caregiver notifications are not connected yet.');
  };

  const handleLogout = () => {
    logout();
    navigate('/login', { replace: true });
  };

  const firstName = user.full_name.split(' ')[0];

  return (
    <div className="pt">
      <aside className="pt-side">
        <div className="logo pt-logo">SafeMotion <span>AI</span></div>
        <a className="pt-link on" href="#top">Home</a>
        <a className="pt-link" href="#history">My history</a>
        <a className="pt-link" href="#notifications">Notifications</a>
        <a className="pt-link" href="#profile">Profile &amp; language</a>
        <button className="pt-link pt-link-bottom" onClick={handleLogout}>
          Log out
        </button>
      </aside>

      <main className="pt-main" id="top">
        <div className="pt-top">
          <div>
            <p className="eyebrow">Patient</p>
            <h2 className="pt-title">Hello, {firstName}</h2>
          </div>
          <ThemeToggle />
        </div>

        {fallActive && (
          <div className="pt-alert">
            <div>
              <strong className="pt-alert-title">A fall was detected.</strong>
              <p className="muted">Please check on yourself. If you need help, contact your caregiver.</p>
            </div>
          </div>
        )}

        {error && <p className="form-error">{error}</p>}

        <div className="pt-grid2">
          <section className="glass pt-monitor">
            <p className="eyebrow">Monitoring status</p>
            <h3 className="pt-status">{running ? 'Active' : 'Paused'}</h3>
            <p className="muted">{subtitle}</p>

            <button className="pt-toggle" onClick={toggleMonitoring} disabled={busy}>
              {busy ? (
                'Please wait…'
              ) : running ? (
                <>Stop<br />monitoring</>
              ) : (
                <>Start<br />monitoring</>
              )}
            </button>

            <p className="muted" style={{ fontSize: 13 }}>
              Video is processed on this device.
            </p>

            {status?.error && (
              <p className="form-error" style={{ marginTop: 12 }}>{status.error}</p>
            )}
          </section>

          <div className="pt-stack">
            <section className="glass" id="notifications">
              <h3 style={{ marginBottom: 8 }}>Safety notice</h3>
              <p className="muted" style={{ fontSize: 14, lineHeight: 1.6 }}>
                Take your time when standing up.
              </p>
            </section>

            <section className="glass" style={{ borderColor: 'rgba(34, 197, 94, 0.4)' }}>
              <h3 style={{ marginBottom: 6 }}>Need help?</h3>
              <p className="muted" style={{ fontSize: 14, marginBottom: 16 }}>
                Send a request to your caregiver.
              </p>
              <button className="btn btn-primary pt-block" onClick={requestHelp}>
                Request caregiver assistance
              </button>
              {helpNote && (
                <p className="muted" style={{ fontSize: 13, marginTop: 10 }}>{helpNote}</p>
              )}
            </section>
          </div>
        </div>

        <section className="glass" id="history" style={{ marginTop: 24 }}>
          <h3 style={{ marginBottom: 6 }}>My fall history</h3>

          {falls.length === 0 && (
            <p className="muted" style={{ fontSize: 14 }}>No falls recorded yet.</p>
          )}

          {falls.map((fall) => (
            <div className="pt-event" key={fall.id}>
              <span>
                {formatTime(fall.detected_at)} · {fall.fall_type} ·{' '}
                {fall.acknowledged_at ? 'Seen by caregiver' : 'Not yet seen'}
              </span>
              <span className="tag2 t-fall">Fall</span>
            </div>
          ))}
        </section>

        <section className="glass" id="profile" style={{ marginTop: 24, maxWidth: 520 }}>
          <h3 style={{ marginBottom: 14 }}>Profile &amp; language</h3>

          <div className="field">
            <label htmlFor="display-language">Display language</label>
            <select id="display-language" value={language} onChange={changeLanguage}>
              {LANGUAGES.map((lang) => (
                <option key={lang} value={lang}>{lang}</option>
              ))}
            </select>
          </div>

          <div className="pt-row" style={{ borderBottom: 0 }}>
            <span>Safety notifications</span>
            <span className="pill"><span className="dot" /> On</span>
          </div>
        </section>
      </main>
    </div>
  );
}