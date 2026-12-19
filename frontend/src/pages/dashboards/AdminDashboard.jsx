import { useCallback, useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import * as api from '../../services/api';
import ThemeToggle from '../../components/ThemeToggle';

const POLL_MS = 5000;

// The database stores times in UTC without a timezone marker
function formatTime(value) {
  if (!value) return '—';
  const date = new Date(value.replace(' ', 'T') + 'Z');
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

function formatSeconds(value) {
  if (value === null || value === undefined) return '—';
  return value < 60 ? `${value}s` : `${Math.round(value / 60)}m`;
}

export default function AdminDashboard() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const [overview, setOverview] = useState(null);
  const [users, setUsers] = useState([]);
  const [assignments, setAssignments] = useState([]);
  const [form, setForm] = useState({ caregiver_id: '', patient_id: '' });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');

  const refresh = useCallback(async () => {
    try {
      const [overviewData, userList, assignmentList] = await Promise.all([
        api.getAdminOverview(),
        api.getAdminUsers(),
        api.getAssignments(),
      ]);
      setOverview(overviewData);
      setUsers(userList);
      setAssignments(assignmentList);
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

  const caregivers = useMemo(() => users.filter((u) => u.role === 'caregiver'), [users]);
  const patients = useMemo(() => users.filter((u) => u.role === 'patient'), [users]);

  const maxDaily = Math.max(1, ...(overview?.daily_falls ?? []).map((d) => d.count));

  const assignPatient = (patientId) => {
    setForm((current) => ({ ...current, patient_id: String(patientId) }));
    setMessage('');
    document.getElementById('assign')?.scrollIntoView({ behavior: 'smooth' });
  };

  const submitAssignment = async (e) => {
    e.preventDefault();
    if (!form.caregiver_id || !form.patient_id) {
      setError('Choose a caregiver and a patient.');
      return;
    }
    setBusy(true);
    setError('');
    setMessage('');
    try {
      await api.createAssignment(Number(form.caregiver_id), Number(form.patient_id));
      setMessage('Caregiver assigned to patient.');
      setForm({ caregiver_id: '', patient_id: '' });
      await refresh();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/login', { replace: true });
  };

  const stats = overview
    ? [
        {
          label: 'Total users',
          value: overview.total_users,
          note: `+${overview.new_users_week} this week`,
        },
        {
          label: 'Monitoring now',
          value: overview.monitoring_now,
          note: `of ${patients.length} patients`,
        },
        {
          label: 'Falls this week',
          value: overview.falls_week,
          note: 'last 7 days',
        },
        {
          label: 'Avg. response time',
          value: formatSeconds(overview.avg_response_seconds),
          note: 'detection to acknowledgement',
        },
      ]
    : [];

  return (
    <div className="ad">
      <aside className="ad-side">
        <div className="logo ad-logo">SafeMotion <span>AI</span></div>
        <a className="ad-link on" href="#top">Overview</a>
        <a className="ad-link" href="#users">Users</a>
        <a className="ad-link" href="#assignments">Assignments</a>
        <a className="ad-link" href="#activity">Activity log</a>
        <button className="ad-link ad-link-bottom" onClick={handleLogout}>
          Log out
        </button>
      </aside>

      <main className="ad-main" id="top">
        <div className="ad-top">
          <div>
            <p className="eyebrow">Administrator</p>
            <h2 className="ad-title">System overview</h2>
            <p className="muted ad-small">Signed in as {user.full_name}</p>
          </div>
          <ThemeToggle />
        </div>

        {error && <p className="form-error">{error}</p>}

        <div className="ad-stats">
          {stats.map((stat) => (
            <section className="glass ad-stat" key={stat.label}>
              <span className="muted ad-small">{stat.label}</span>
              <div className="ad-stat-n">{stat.value}</div>
              <small className="muted">{stat.note}</small>
            </section>
          ))}
        </div>

        <div className="ad-grid2">
          <section className="glass">
            <h3 className="ad-card-title">Falls detected, last 7 days</h3>
            <div className="ad-bars">
              {(overview?.daily_falls ?? []).map((day) => (
                <div className="ad-bar-col" key={day.date} title={`${day.count} falls`}>
                  <div
                    className={`ad-bar ${day.count > 0 && day.count === maxDaily ? 'hi' : ''}`}
                    style={{
                      height: day.count ? `${Math.max(8, (day.count / maxDaily) * 100)}%` : '3%',
                    }}
                  />
                </div>
              ))}
            </div>
            <div className="ad-bar-labels">
              {(overview?.daily_falls ?? []).map((day) => (
                <span key={day.date}>{day.label}</span>
              ))}
            </div>
          </section>

          <section className="glass" id="activity">
            <h3 className="ad-card-title">Recent activity</h3>
            {(overview?.recent ?? []).length === 0 && (
              <p className="muted ad-small">No activity yet.</p>
            )}
            {(overview?.recent ?? []).map((event, index) => (
              <div className="ad-event" key={`${event.at}-${index}`}>
                <span>{event.text}</span>
                <span className="muted ad-small">{formatTime(event.at)}</span>
              </div>
            ))}
          </section>
        </div>

        <section className="glass ad-section" id="assign">
          <h3 className="ad-card-title">Assign caregiver to patient</h3>
          <form className="ad-form" onSubmit={submitAssignment}>
            <div className="field">
              <label htmlFor="caregiver">Caregiver</label>
              <select
                id="caregiver"
                value={form.caregiver_id}
                onChange={(e) => setForm({ ...form, caregiver_id: e.target.value })}
              >
                <option value="">Select a caregiver</option>
                {caregivers.map((c) => (
                  <option key={c.id} value={c.id}>{c.full_name}</option>
                ))}
              </select>
            </div>
            <div className="field">
              <label htmlFor="patient">Patient</label>
              <select
                id="patient"
                value={form.patient_id}
                onChange={(e) => setForm({ ...form, patient_id: e.target.value })}
              >
                <option value="">Select a patient</option>
                {patients.map((p) => (
                  <option key={p.id} value={p.id}>{p.full_name}</option>
                ))}
              </select>
            </div>
            <button className="btn btn-primary" type="submit" disabled={busy}>
              {busy ? 'Assigning…' : 'Assign'}
            </button>
          </form>
          {message && <p className="ad-msg">{message}</p>}
        </section>

        <section className="glass ad-section" id="users">
          <h3 className="ad-card-title">User management</h3>
          <div className="ad-table-wrap">
            <table className="ad-table">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Role</th>
                  <th>Linked to</th>
                  <th>Status</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {users.map((u) => (
                  <tr key={u.id}>
                    <td>
                      <b>{u.full_name}</b>
                      <p className="muted ad-small">{u.email}</p>
                    </td>
                    <td><span className="ad-role">{u.role}</span></td>
                    <td>
                      {u.role === 'patient' && (
                        u.caregiver_count > 0
                          ? `${u.caregiver_count} caregiver${u.caregiver_count > 1 ? 's' : ''}`
                          : <span className="muted">Unassigned</span>
                      )}
                      {u.role === 'caregiver' && `${u.patient_count} patient${u.patient_count === 1 ? '' : 's'}`}
                      {u.role === 'admin' && <span className="muted">—</span>}
                    </td>
                    <td>
                      {u.role === 'patient' ? (
                        <span className="pill">
                          <span className={`dot ${u.monitoring ? '' : 'off'}`} />
                          {u.monitoring ? 'Monitoring' : 'Not monitoring'}
                        </span>
                      ) : (
                        <span className="pill"><span className="dot" /> Active</span>
                      )}
                    </td>
                    <td>
                      {u.role === 'patient' && u.caregiver_count === 0 && (
                        <button className="btn btn-sm btn-primary" onClick={() => assignPatient(u.id)}>
                          Assign
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
                {users.length === 0 && (
                  <tr><td colSpan="5" className="muted">No users yet.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </section>

        <section className="glass ad-section" id="assignments">
          <h3 className="ad-card-title">Assignments</h3>
          <div className="ad-table-wrap">
            <table className="ad-table">
              <thead>
                <tr>
                  <th>Caregiver</th>
                  <th>Patient</th>
                  <th>Assigned</th>
                </tr>
              </thead>
              <tbody>
                {assignments.map((a) => (
                  <tr key={a.id}>
                    <td>{a.caregiver_name}</td>
                    <td>{a.patient_name}</td>
                    <td className="muted">{formatTime(a.created_at)}</td>
                  </tr>
                ))}
                {assignments.length === 0 && (
                  <tr><td colSpan="3" className="muted">No assignments yet.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </section>
      </main>
    </div>
  );
}