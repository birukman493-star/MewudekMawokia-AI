import { useCallback, useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import * as api from '../../services/api';
import ThemeToggle from '../../components/ThemeToggle';

const POLL_MS = 2000;
const LANG_KEY = 'caregiver_voice_language';
const LANGUAGES = ['Amharic', 'Afaan Oromo', 'English'];

// The database stores times in UTC without a timezone marker
function formatTime(value) {
  if (!value) return '—';
  const date = new Date(value.replace(' ', 'T') + 'Z');
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

function greeting() {
  const hour = new Date().getHours();
  if (hour < 12) return 'Good morning';
  if (hour < 18) return 'Good afternoon';
  return 'Good evening';
}

function initials(name) {
  return name
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join('');
}

export default function CaregiverDashboard() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const [patients, setPatients] = useState([]);
  const [statuses, setStatuses] = useState({});   // patient id -> live status
  const [falls, setFalls] = useState([]);         // all falls, newest first
  const [filter, setFilter] = useState('all');
  const [error, setError] = useState('');
  const [note, setNote] = useState('');
  const [language, setLanguage] = useState(
    () => localStorage.getItem(LANG_KEY) || 'Amharic'
  );

  const refresh = useCallback(async () => {
    try {
      const list = await api.getAssignedPatients();

      const [statusList, fallLists] = await Promise.all([
        Promise.all(list.map((p) => api.getMonitorStatus(p.id).catch(() => null))),
        Promise.all(
          list.map((p) =>
            api
              .getPatientFalls(p.id)
              .then((rows) =>
                rows.map((row) => ({
                  ...row,
                  patient_id: p.id,
                  patient_name: p.full_name,
                }))
              )
              .catch(() => [])
          )
        ),
      ]);

      setPatients(list);
      setStatuses(
        Object.fromEntries(list.map((p, i) => [p.id, statusList[i]]))
      );
      setFalls(
        fallLists.flat().sort((a, b) => b.detected_at.localeCompare(a.detected_at))
      );
      setError('');
    } catch (err) {
      setError(err.message);
    }
  }, []);

  useEffect(() => {
    refresh();
    const timer = setInterval(refresh, POLL_MS);
    return () => clearInterval(timer);
  }, [refresh]);

  // Newest fall that nobody has acknowledged yet
  const pendingFall = useMemo(
    () => falls.find((fall) => !fall.acknowledged_at) || null,
    [falls]
  );

  const visibleFalls = useMemo(
    () =>
      filter === 'all'
        ? falls
        : falls.filter((fall) => String(fall.patient_id) === filter),
    [falls, filter]
  );

  const lastFallFor = (patientId) =>
    falls.find((fall) => fall.patient_id === patientId) || null;

  const acknowledge = async (fallId) => {
    setNote('');
    try {
      await api.acknowledgeFall(fallId);
      await refresh();
    } catch (err) {
      setError(err.message);
    }
  };

  const changeLanguage = (e) => {
    setLanguage(e.target.value);
    localStorage.setItem(LANG_KEY, e.target.value);
  };

  const handleLogout = () => {
    logout();
    navigate('/login', { replace: true });
  };

  const firstName = user.full_name.split(' ')[0];

  return (
    <div className="cg">
      <aside className="cg-side">
        <div className="logo cg-logo">SafeMotion <span>AI</span></div>
        <a className="cg-link on" href="#top">Home</a>
        <a className="cg-link" href="#patients">My patients</a>
        <a className="cg-link" href="#alerts">Alerts</a>
        <a className="cg-link" href="#history">Fall history</a>
        <a className="cg-link" href="#voice">Voice alerts</a>
        <a className="cg-link" href="#profile">Profile</a>
        <button className="cg-link cg-link-bottom" onClick={handleLogout}>
          Log out
        </button>
      </aside>

      <main className="cg-main" id="top">
        <div className="cg-top">
          <div>
            <p className="eyebrow">Caregiver</p>
            <h2 className="cg-title">{greeting()}, {firstName}</h2>
          </div>
          <div className="cg-top-right">
            <span className="pill">
              {patients.length} assigned {patients.length === 1 ? 'patient' : 'patients'}
            </span>
            <ThemeToggle />
          </div>
        </div>

        {error && <p className="form-error">{error}</p>}

        <div id="alerts">
          {pendingFall ? (
            <div className="cg-alertbar">
              <div className="cg-alert-info">
                <span className="dot alert" />
                <div>
                  <b className="cg-alert-title">
                    Possible fall · {pendingFall.patient_name}
                  </b>
                  <p className="muted cg-small">
                    {pendingFall.fall_type} · Detected {formatTime(pendingFall.detected_at)}
                  </p>
                </div>
              </div>
              <div className="cg-actions">
                <button
                  className="btn btn-sm cg-danger"
                  onClick={() =>
                    setNote('Phone numbers are not stored yet, so calls cannot be placed from here.')
                  }
                >
                  Call patient
                </button>
                <button
                  className="btn btn-sm btn-primary"
                  onClick={() => acknowledge(pendingFall.id)}
                >
                  Acknowledge
                </button>
              </div>
            </div>
          ) : (
            <div className="cg-alertbar cg-alertbar-ok">
              <div className="cg-alert-info">
                <span className="dot" />
                <b className="cg-alert-title">No pending fall alerts</b>
              </div>
            </div>
          )}
          {note && <p className="muted cg-small cg-note">{note}</p>}
        </div>

        <div className="cg-grid3" id="patients">
          {patients.map((p) => {
            const live = statuses[p.id];
            const running = Boolean(live?.running);
            const alerting = live?.fall_state === 'Fall Detected';
            const last = lastFallFor(p.id);

            return (
              <section className="glass cg-card" key={p.id}>
                <div className="cg-patient-head">
                  <div className="cg-avatar">{initials(p.full_name)}</div>
                  <div>
                    <b>{p.full_name}</b>
                    <p className="muted cg-small">{p.email}</p>
                  </div>
                </div>

                <span className="pill">
                  <span className={`dot ${alerting ? 'alert' : ''}`} />
                  {alerting ? 'Fall alert' : running ? 'Monitoring' : 'Not monitoring'}
                </span>

                <div className="cg-row">
                  <span>Posture</span>
                  <span>{running ? live.posture : '—'}</span>
                </div>
                <div className="cg-row">
                  <span>Activity</span>
                  <span className="muted">{running ? live.activity : '—'}</span>
                </div>
                <div className="cg-row">
                  <span>Last fall</span>
                  <span className="muted">{last ? formatTime(last.detected_at) : 'None'}</span>
                </div>
              </section>
            );
          })}

          {patients.length === 0 && (
            <p className="muted">No patients assigned yet. Ask an admin to assign you.</p>
          )}
        </div>

        <div className="cg-grid2">
          <section className="glass" id="history">
            <div className="cg-head">
              <h3>Fall history</h3>
              <select
                className="cg-filter"
                value={filter}
                onChange={(e) => setFilter(e.target.value)}
              >
                <option value="all">All patients</option>
                {patients.map((p) => (
                  <option key={p.id} value={String(p.id)}>{p.full_name}</option>
                ))}
              </select>
            </div>

            {visibleFalls.length === 0 && (
              <p className="muted" style={{ fontSize: 14 }}>No falls recorded.</p>
            )}

            {visibleFalls.map((fall) => (
              <div className="cg-event" key={fall.id}>
                <div>
                  <span>{fall.patient_name} · {fall.fall_type}</span>
                  <p className="muted cg-small">{formatTime(fall.detected_at)}</p>
                </div>
                <div className="cg-event-right">
                  <span className={`tag2 ${fall.acknowledged_at ? 't-ok' : 't-fall'}`}>
                    {fall.acknowledged_at ? 'Seen' : 'Fall'}
                  </span>
                  {!fall.acknowledged_at && (
                    <button className="btn btn-sm" onClick={() => acknowledge(fall.id)}>
                      Acknowledge
                    </button>
                  )}
                </div>
              </div>
            ))}
          </section>

          <div className="cg-stack">
            <section className="glass" id="voice">
              <h3 style={{ marginBottom: 10 }}>AI voice alert</h3>

              <div className="field">
                <label htmlFor="voice-language">Language</label>
                <select id="voice-language" value={language} onChange={changeLanguage}>
                  {LANGUAGES.map((lang) => (
                    <option key={lang} value={lang}>{lang}</option>
                  ))}
                </select>
              </div>

              <div className="cg-row">
                <span>Speak alerts aloud</span>
                <span className="pill">Not connected</span>
              </div>
              <div className="cg-row" style={{ borderBottom: 0 }}>
                <span>SMS fallback after 30s</span>
                <span className="pill">Not connected</span>
              </div>
            </section>

            <section className="glass" id="profile">
              <h3 style={{ marginBottom: 10 }}>Profile</h3>
              <div className="cg-row">
                <span>Name</span>
                <span>{user.full_name}</span>
              </div>
              <div className="cg-row" style={{ borderBottom: 0 }}>
                <span>Email</span>
                <span className="muted">{user.email}</span>
              </div>
            </section>
          </div>
        </div>
      </main>
    </div>
  );
}