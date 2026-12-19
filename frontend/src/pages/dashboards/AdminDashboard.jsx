import { useCallback, useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import * as api from '../../services/api';
import ThemeToggle from '../../components/ThemeToggle';
import Icon from '../../components/Icon';
import '../../styles/admin.css';

const REFRESH_MS = 8000;
const ROLES = ['patient', 'caregiver', 'admin'];
const STATES = ['Walking', 'Standing', 'Sitting', 'Resting', 'Lying', 'Sleeping'];
const STATE_COLOR = {
  Walking: '#0ea5e9',
  Standing: '#7dd3fc',
  Sitting: '#22c55e',
  Resting: '#86efac',
  Lying: '#a78bfa',
  Sleeping: '#6d28d9',
};
const SECTIONS = [
  { id: 'overview', label: 'Overview', icon: 'dashboard' },
  { id: 'users', label: 'Users', icon: 'users' },
  { id: 'activity', label: 'Activity', icon: 'activity' },
  { id: 'falls', label: 'Fall alerts', icon: 'alert' },
  { id: 'settings', label: 'Settings', icon: 'settings' },
  { id: 'profile', label: 'Profile', icon: 'profile' },
];

// The database stores times in UTC without a timezone marker
function formatTime(value) {
  if (!value) return '—';
  const date = new Date(value.replace(' ', 'T') + 'Z');
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

function minutesText(value) {
  const number = Number(value || 0);
  return number >= 10 ? number.toFixed(0) : number.toFixed(1);
}

function initials(name) {
  return (name || '')
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join('');
}

function StatCard({ icon, tone, label, value, note }) {
  return (
    <section className="glass adm-stat-card">
      <div className={`adm-tile ${tone}`}>
        <Icon name={icon} size={22} />
      </div>
      <div>
        <span className="muted ad-small">{label}</span>
        <div className="adm-stat-value">{value}</div>
        <small className="muted">{note}</small>
      </div>
    </section>
  );
}

function FallTable({ rows }) {
  if (rows.length === 0) {
    return <p className="adm-empty">No fall alerts recorded yet.</p>;
  }

  return (
    <div className="ad-table-wrap">
      <table className="ad-table">
        <thead>
          <tr>
            <th>Patient</th>
            <th>Type</th>
            <th>Time</th>
            <th>Place</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((fall) => (
            <tr key={fall.id}>
              <td>{fall.patient_name}</td>
              <td>{fall.fall_type}</td>
              <td>{formatTime(fall.detected_at)}</td>
              <td>{fall.place_label || <span className="muted">—</span>}</td>
              <td>
                <span className={`adm-badge ${fall.acknowledged_at ? 'ok' : 'alert'}`}>
                  {fall.acknowledged_at ? 'Acknowledged' : 'Open'}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function UserModal({ mode, target, busy, onClose, onSave }) {
  const [form, setForm] = useState({
    full_name: target?.full_name || '',
    email: target?.email || '',
    role: target?.role || 'patient',
    is_active: target ? Boolean(target.is_active) : true,
    password: '',
  });

  const update = (key) => (e) =>
    setForm((current) => ({
      ...current,
      [key]: e.target.type === 'checkbox' ? e.target.checked : e.target.value,
    }));

  const submit = (e) => {
    e.preventDefault();
    onSave(form);
  };

  return (
    <div className="adm-backdrop" onClick={onClose}>
      <form className="adm-modal" onClick={(e) => e.stopPropagation()} onSubmit={submit}>
        <div className="adm-modal-head">
          <h3>{mode === 'create' ? 'New user' : 'Edit user'}</h3>
          <button type="button" className="adm-x" onClick={onClose} aria-label="Close">×</button>
        </div>

        <div className="adm-form-grid">
          <div className="field">
            <label htmlFor="um-name">Full name</label>
            <input id="um-name" value={form.full_name} onChange={update('full_name')} required />
          </div>
          <div className="field">
            <label htmlFor="um-email">Email</label>
            <input id="um-email" type="email" value={form.email} onChange={update('email')} required />
          </div>
          <div className="field">
            <label htmlFor="um-role">Role</label>
            <select id="um-role" value={form.role} onChange={update('role')}>
              {ROLES.map((role) => (
                <option key={role} value={role}>{role}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="um-password">
              {mode === 'create' ? 'Password' : 'New password (optional)'}
            </label>
            <input
              id="um-password"
              type="password"
              minLength={mode === 'create' ? 8 : undefined}
              placeholder={mode === 'create' ? 'Min. 8 characters' : 'Leave blank to keep'}
              value={form.password}
              onChange={update('password')}
              required={mode === 'create'}
            />
          </div>
        </div>

        {mode === 'edit' && (
          <label className="adm-check">
            <input type="checkbox" checked={form.is_active} onChange={update('is_active')} />
            Account is active
          </label>
        )}

        <div className="adm-modal-actions">
          <button type="button" className="btn btn-sm" onClick={onClose}>Cancel</button>
          <button className="btn btn-sm btn-primary" type="submit" disabled={busy}>
            {busy ? 'Saving…' : 'Save'}
          </button>
        </div>
      </form>
    </div>
  );
}

function ViewModal({ detail, onClose }) {
  const u = detail.user;
  const linkedTitle =
    u.role === 'patient' ? 'Caregivers' : u.role === 'caregiver' ? 'Patients' : 'Linked users';

  return (
    <div className="adm-backdrop" onClick={onClose}>
      <div className="adm-modal" onClick={(e) => e.stopPropagation()}>
        <div className="adm-modal-head">
          <h3>{u.full_name}</h3>
          <button className="adm-x" onClick={onClose} aria-label="Close">×</button>
        </div>

        <div className="adm-kv">
          <div><span>Email</span><b>{u.email}</b></div>
          <div><span>Role</span><b>{u.role}</b></div>
          <div><span>Status</span><b>{u.is_active ? 'Active' : 'Deactivated'}</b></div>
          <div><span>Created</span><b>{formatTime(u.created_at)}</b></div>
        </div>

        <h4 className="adm-sub">{linkedTitle}</h4>
        {detail.linked.length === 0 ? (
          <p className="adm-empty">Nothing linked yet.</p>
        ) : (
          <ul className="adm-list">
            {detail.linked.map((item) => (
              <li key={item.id}>
                {item.full_name} <span className="muted">{item.email}</span>
              </li>
            ))}
          </ul>
        )}

        {u.role === 'patient' && (
          <>
            <h4 className="adm-sub">Recent falls</h4>
            {detail.recent_falls.length === 0 ? (
              <p className="adm-empty">No falls recorded.</p>
            ) : (
              <ul className="adm-list">
                {detail.recent_falls.map((fall) => (
                  <li key={fall.id}>
                    {formatTime(fall.detected_at)} · {fall.fall_type}
                    {fall.place_label ? ` · ${fall.place_label}` : ''} ·{' '}
                    {fall.acknowledged_at ? 'Acknowledged' : 'Open'}
                  </li>
                ))}
              </ul>
            )}
          </>
        )}
      </div>
    </div>
  );
}

export default function AdminDashboard() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const [section, setSection] = useState('overview');
  const [overview, setOverview] = useState(null);
  const [users, setUsers] = useState([]);
  const [assignments, setAssignments] = useState([]);
  const [settings, setSettings] = useState({ public_registration: true });
  const [patientActivity, setPatientActivity] = useState([]);
  const [falls, setFalls] = useState([]);
  const [liveStatus, setLiveStatus] = useState({});
  const [activityDays, setActivityDays] = useState(7);
  const [activityRows, setActivityRows] = useState([]);
  const [search, setSearch] = useState('');
  const [roleFilter, setRoleFilter] = useState('all');
  const [modal, setModal] = useState(null);
  const [assignForm, setAssignForm] = useState({ caregiver_id: '', patient_id: '' });
  const [pwForm, setPwForm] = useState({ password: '', confirm: '' });
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const loadAll = useCallback(async () => {
    try {
      const [ov, list, asg, cfg, pact, fl] = await Promise.all([
        api.getAdminOverview(),
        api.getAdminUsers(),
        api.getAssignments(),
        api.getAdminSettings(),
        api.getAdminPatientActivity(activityDays),
        api.getAdminFalls(30),
      ]);

      setOverview(ov);
      setUsers(list);
      setAssignments(asg);
      setSettings(cfg);
      setPatientActivity(pact);
      setFalls(fl);

      // Live status only for patients who are being monitored right now
      const monitored = list.filter((u) => u.role === 'patient' && u.monitoring);
      const statuses = await Promise.all(
        monitored.map((u) => api.getMonitorStatus(u.id).catch(() => null))
      );
      setLiveStatus(Object.fromEntries(monitored.map((u, i) => [u.id, statuses[i]])));
      setError('');
    } catch (err) {
      setError(err.message);
    }
  }, [activityDays]);

  const loadActivity = useCallback(async () => {
    try {
      setActivityRows(await api.getAdminActivity(activityDays));
    } catch (err) {
      setError(err.message);
    }
  }, [activityDays]);

  useEffect(() => {
    loadAll();
    loadActivity();
    const timer = setInterval(() => {
      loadAll();
      loadActivity();
    }, REFRESH_MS);
    return () => clearInterval(timer);
  }, [loadAll, loadActivity]);

  // Activity grouped by day, with minutes per state
  const activityByDay = useMemo(() => {
    const byDate = {};
    activityRows.forEach((row) => {
      byDate[row.date] = byDate[row.date] || {};
      byDate[row.date][row.state] = (byDate[row.date][row.state] || 0) + row.minutes;
    });
    return Object.keys(byDate)
      .sort()
      .map((date) => ({
        date,
        states: byDate[date],
        total: Object.values(byDate[date]).reduce((sum, value) => sum + value, 0),
      }));
  }, [activityRows]);

  const maxDayMinutes = Math.max(1, ...activityByDay.map((day) => day.total));
  const dailyFalls = overview?.daily_falls ?? [];
  const maxFalls = Math.max(1, ...dailyFalls.map((day) => day.count));
  const roleCount = overview?.users_by_role || {};
  const monitoredPatients = users.filter((u) => u.role === 'patient' && u.monitoring);
  const caregiverOptions = users.filter((u) => u.role === 'caregiver' && u.is_active);
  const patientOptions = users.filter((u) => u.role === 'patient' && u.is_active);

  const visibleUsers = users.filter((u) => {
    const matchesRole = roleFilter === 'all' || u.role === roleFilter;
    const text = `${u.full_name} ${u.email}`.toLowerCase();
    return matchesRole && text.includes(search.trim().toLowerCase());
  });

  // Runs one change, shows the result, and refreshes the data. Returns true on success.
  const run = async (action, successText) => {
    setBusy(true);
    setError('');
    setNotice('');
    try {
      await action();
      setNotice(successText);
      await loadAll();
      return true;
    } catch (err) {
      setError(err.message);
      return false;
    } finally {
      setBusy(false);
    }
  };

  const toggleRegistration = () =>
    run(async () => {
      setSettings(await api.saveAdminSettings(!settings.public_registration));
    }, 'Registration setting saved.');

  const toggleActive = (target) =>
    run(
      () => api.updateAdminUser(target.id, { is_active: !target.is_active }),
      target.is_active ? 'User deactivated.' : 'User activated.'
    );

  const removeUser = (target) => {
    if (!window.confirm(`Delete ${target.full_name}? This cannot be undone.`)) return;
    run(() => api.deleteAdminUser(target.id), 'User deleted.');
  };

  const openView = async (target) => {
    try {
      setModal({ mode: 'view', detail: await api.getAdminUser(target.id) });
    } catch (err) {
      setError(err.message);
    }
  };

  const saveUser = async (form) => {
    let ok;
    if (modal.mode === 'create') {
      ok = await run(
        () =>
          api.createAdminUser({
            full_name: form.full_name,
            email: form.email,
            password: form.password,
            role: form.role,
          }),
        'User created.'
      );
    } else {
      const payload = {
        full_name: form.full_name,
        email: form.email,
        role: form.role,
        is_active: form.is_active,
      };
      if (form.password) payload.password = form.password;
      ok = await run(() => api.updateAdminUser(modal.user.id, payload), 'User updated.');
    }
    if (ok) setModal(null);
  };

  const assign = (e) => {
    e.preventDefault();
    if (!assignForm.caregiver_id || !assignForm.patient_id) {
      setError('Choose a caregiver and a patient.');
      return;
    }
    run(async () => {
      await api.createAssignment(Number(assignForm.caregiver_id), Number(assignForm.patient_id));
      setAssignForm({ caregiver_id: '', patient_id: '' });
    }, 'Caregiver assigned.');
  };

  const changeOwnPassword = (e) => {
    e.preventDefault();
    if (pwForm.password.length < 8) {
      setError('Password must be at least 8 characters.');
      return;
    }
    if (pwForm.password !== pwForm.confirm) {
      setError('Passwords do not match.');
      return;
    }
    run(async () => {
      await api.updateAdminUser(user.id, { password: pwForm.password });
      setPwForm({ password: '', confirm: '' });
    }, 'Password updated.');
  };

  const handleLogout = () => {
    logout();
    navigate('/login', { replace: true });
  };

  const sectionLabel = SECTIONS.find((s) => s.id === section)?.label || '';

  return (
    <div className="ad adm">
      <aside className="ad-side">
        <div className="logo ad-logo">SafeMotion <span>AI</span></div>

        {SECTIONS.map((item) => (
          <button
            key={item.id}
            className={`ad-link ${section === item.id ? 'on' : ''}`}
            onClick={() => setSection(item.id)}
          >
            <Icon name={item.icon} size={18} />
            {item.label}
          </button>
        ))}

        <button className="ad-link ad-link-bottom" onClick={handleLogout}>
          <Icon name="logout" size={18} />
          Log out
        </button>
      </aside>

      <main className="ad-main">
        <div className="ad-top">
          <div>
            <p className="eyebrow">Administrator</p>
            <h2 className="ad-title">{sectionLabel}</h2>
            <p className="muted ad-small">Signed in as {user.full_name}</p>
          </div>
          <ThemeToggle />
        </div>

        {notice && <p className="adm-notice ok">{notice}</p>}
        {error && <p className="adm-notice err">{error}</p>}

        {/* ---------- OVERVIEW ---------- */}
        {section === 'overview' && (
          <>
            <div className="ad-stats">
              <StatCard
                icon="users"
                tone="blue"
                label="Total users"
                value={overview?.total_users ?? '—'}
                note={`+${overview?.new_users_week ?? 0} this week`}
              />
              <StatCard
                icon="profile"
                tone="mint"
                label="Patients"
                value={roleCount.patient ?? 0}
                note="People being monitored"
              />
              <StatCard
                icon="shield"
                tone="lavender"
                label="Caregivers"
                value={roleCount.caregiver ?? 0}
                note="Responsible for patients"
              />
              <StatCard
                icon="alert"
                tone="rose"
                label="Falls this week"
                value={overview?.falls_week ?? 0}
                note={`${overview?.falls_total ?? 0} recorded in total`}
              />
            </div>

            <div className="ad-grid2">
              <section className="glass adm-card">
                <h3 className="ad-card-title">Falls, last 7 days</h3>
                <div className="ad-bars">
                  {dailyFalls.map((day) => (
                    <div className="ad-bar-col" key={day.date} title={`${day.count} falls`}>
                      <div
                        className={`ad-bar ${day.count > 0 && day.count === maxFalls ? 'hi' : ''}`}
                        style={{
                          height: day.count ? `${Math.max(10, (day.count / maxFalls) * 100)}%` : '3%',
                        }}
                      />
                    </div>
                  ))}
                </div>
                <div className="ad-bar-labels">
                  {dailyFalls.map((day) => (
                    <span key={day.date}>{day.label}</span>
                  ))}
                </div>
              </section>

              <section className="glass adm-card">
                <h3 className="ad-card-title">Monitoring now</h3>
                {monitoredPatients.length === 0 && (
                  <p className="adm-empty">No patient is being monitored right now.</p>
                )}
                {monitoredPatients.map((p) => {
                  const live = liveStatus[p.id];
                  const fallNow = live?.fall_state === 'Fall Detected';
                  return (
                    <div className="adm-live" key={p.id}>
                      <div>
                        <b>{p.full_name}</b>
                        <p className="muted ad-small">
                          {live?.posture ?? '—'} · {live?.activity ?? '—'}
                        </p>
                      </div>
                      <span className={`adm-badge ${fallNow ? 'alert' : 'ok'}`}>
                        {fallNow ? 'Fall detected' : live?.rest_state ?? 'Monitoring'}
                      </span>
                    </div>
                  );
                })}
              </section>
            </div>

            <section className="glass adm-card">
              <div className="ad-top" style={{ marginBottom: 12 }}>
                <h3 className="ad-card-title" style={{ margin: 0 }}>Quick actions</h3>
              </div>
              <div className="adm-toolbar">
                <button className="btn btn-sm btn-primary" onClick={() => setModal({ mode: 'create' })}>
                  <Icon name="plus" size={16} /> New user
                </button>
                <button className="btn btn-sm" onClick={() => setSection('activity')}>
                  <Icon name="activity" size={16} /> View activity
                </button>
                <button className="btn btn-sm" onClick={() => setSection('falls')}>
                  <Icon name="alert" size={16} /> Fall alerts
                </button>
                <button className="btn btn-sm" onClick={() => setSection('settings')}>
                  <Icon name="settings" size={16} /> Settings
                </button>
              </div>
            </section>
          </>
        )}

        {/* ---------- USERS ---------- */}
        {section === 'users' && (
          <>
            <section className="glass adm-card">
              <div className="adm-toolbar">
                <div className="adm-search">
                  <Icon name="search" size={16} />
                  <input
                    placeholder="Search by name or email"
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                  />
                </div>
                <select
                  className="adm-select"
                  value={roleFilter}
                  onChange={(e) => setRoleFilter(e.target.value)}
                >
                  <option value="all">All roles</option>
                  {ROLES.map((role) => (
                    <option key={role} value={role}>{role}</option>
                  ))}
                </select>
                <button className="btn btn-sm btn-primary" onClick={() => setModal({ mode: 'create' })}>
                  <Icon name="plus" size={16} /> New user
                </button>
              </div>

              <div className="ad-table-wrap">
                <table className="ad-table">
                  <thead>
                    <tr>
                      <th>Name</th>
                      <th>Role</th>
                      <th>Linked</th>
                      <th>Active</th>
                      <th>Monitoring</th>
                      <th></th>
                    </tr>
                  </thead>
                  <tbody>
                    {visibleUsers.map((u) => (
                      <tr key={u.id}>
                        <td>
                          <b>{u.full_name}</b>
                          <p className="muted ad-small">{u.email}</p>
                        </td>
                        <td><span className="ad-role">{u.role}</span></td>
                        <td>
                          {u.role === 'patient' && `${u.caregiver_count} caregiver(s)`}
                          {u.role === 'caregiver' && `${u.patient_count} patient(s)`}
                          {u.role === 'admin' && <span className="muted">—</span>}
                        </td>
                        <td>
                          <button
                            className={`adm-switch sm ${u.is_active ? 'on' : ''}`}
                            onClick={() => toggleActive(u)}
                            disabled={busy || u.id === user.id}
                            aria-label={u.is_active ? 'Deactivate user' : 'Activate user'}
                          >
                            <span className="adm-knob" />
                          </button>
                        </td>
                        <td>
                          {u.role === 'patient' ? (
                            <span className={`adm-badge ${u.monitoring ? 'ok' : 'off'}`}>
                              {u.monitoring ? 'Monitoring' : 'Idle'}
                            </span>
                          ) : (
                            <span className="muted">—</span>
                          )}
                        </td>
                        <td>
                          <div className="adm-actions">
                            <button className="adm-icon" title="View" onClick={() => openView(u)}>
                              <Icon name="eye" size={16} />
                            </button>
                            <button
                              className="adm-icon"
                              title="Edit"
                              onClick={() => setModal({ mode: 'edit', user: u })}
                            >
                              <Icon name="edit" size={16} />
                            </button>
                            <button
                              className="adm-icon danger"
                              title="Delete"
                              onClick={() => removeUser(u)}
                              disabled={busy || u.id === user.id}
                            >
                              <Icon name="trash" size={16} />
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                    {visibleUsers.length === 0 && (
                      <tr>
                        <td colSpan="6" className="muted">No users match this search.</td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </section>

            <section className="glass adm-card">
              <h3 className="ad-card-title">Assign caregiver to patient</h3>
              <form className="ad-form" onSubmit={assign}>
                <div className="field">
                  <label htmlFor="as-caregiver">Caregiver</label>
                  <select
                    id="as-caregiver"
                    value={assignForm.caregiver_id}
                    onChange={(e) => setAssignForm({ ...assignForm, caregiver_id: e.target.value })}
                  >
                    <option value="">Select a caregiver</option>
                    {caregiverOptions.map((c) => (
                      <option key={c.id} value={c.id}>{c.full_name}</option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label htmlFor="as-patient">Patient</label>
                  <select
                    id="as-patient"
                    value={assignForm.patient_id}
                    onChange={(e) => setAssignForm({ ...assignForm, patient_id: e.target.value })}
                  >
                    <option value="">Select a patient</option>
                    {patientOptions.map((p) => (
                      <option key={p.id} value={p.id}>{p.full_name}</option>
                    ))}
                  </select>
                </div>
                <button className="btn btn-primary" type="submit" disabled={busy}>
                  Assign
                </button>
              </form>

              <div className="ad-table-wrap" style={{ marginTop: 16 }}>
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
                      <tr>
                        <td colSpan="3" className="muted">No assignments yet.</td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </section>
          </>
        )}

        {/* ---------- ACTIVITY ---------- */}
        {section === 'activity' && (
          <>
            <section className="glass adm-card">
              <div className="adm-toolbar" style={{ justifyContent: 'space-between' }}>
                <h3 className="ad-card-title" style={{ margin: 0 }}>Daily activity (minutes)</h3>
                <div className="adm-toolbar" style={{ margin: 0 }}>
                  {[7, 14, 30].map((days) => (
                    <button
                      key={days}
                      className={`btn btn-sm ${activityDays === days ? 'btn-primary' : ''}`}
                      onClick={() => setActivityDays(days)}
                    >
                      {days} days
                    </button>
                  ))}
                </div>
              </div>

              <div className="adm-legend">
                {STATES.map((state) => (
                  <span key={state}>
                    <i style={{ background: STATE_COLOR[state] }} />
                    {state}
                  </span>
                ))}
              </div>

              {activityByDay.length === 0 ? (
                <p className="adm-empty">
                  No activity recorded yet. Activity appears here while a patient is being monitored.
                </p>
              ) : (
                <div className="adm-stack-chart">
                  {activityByDay.map((day) => (
                    <div className="adm-stack-col" key={day.date} title={day.date}>
                      <div
                        className="adm-stack"
                        style={{ height: `${(day.total / maxDayMinutes) * 100}%` }}
                      >
                        {STATES.map((state) =>
                          day.states[state] ? (
                            <div
                              key={state}
                              style={{
                                flexGrow: day.states[state],
                                background: STATE_COLOR[state],
                              }}
                              title={`${state}: ${minutesText(day.states[state])} min`}
                            />
                          ) : null
                        )}
                      </div>
                      <span className="muted ad-small">{day.date.slice(5)}</span>
                    </div>
                  ))}
                </div>
              )}
            </section>

            <section className="glass adm-card">
              <h3 className="ad-card-title">Patient summary, last {activityDays} days</h3>
              <div className="ad-table-wrap">
                <table className="ad-table">
                  <thead>
                    <tr>
                      <th>Patient</th>
                      <th>Walking</th>
                      <th>Sitting</th>
                      <th>Resting</th>
                      <th>Lying</th>
                      <th>Sleeping</th>
                      <th>Falls</th>
                      <th>Last fall</th>
                    </tr>
                  </thead>
                  <tbody>
                    {patientActivity.map((p) => (
                      <tr key={p.id}>
                        <td>
                          <b>{p.full_name}</b>
                          <p className="muted ad-small">{p.email}</p>
                        </td>
                        <td>{minutesText(p.walking_min)} min</td>
                        <td>{minutesText(p.sitting_min)} min</td>
                        <td>{minutesText(p.resting_min)} min</td>
                        <td>{minutesText(p.lying_min)} min</td>
                        <td>{minutesText(p.sleeping_min)} min</td>
                        <td>
                          <span className={`adm-badge ${p.falls > 0 ? 'alert' : 'ok'}`}>{p.falls}</span>
                        </td>
                        <td>{formatTime(p.last_fall_at)}</td>
                      </tr>
                    ))}
                    {patientActivity.length === 0 && (
                      <tr>
                        <td colSpan="8" className="muted">No patients yet.</td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </section>
          </>
        )}

        {/* ---------- FALL ALERTS ---------- */}
        {section === 'falls' && (
          <section className="glass adm-card">
            <h3 className="ad-card-title">Fall alerts, newest first</h3>
            <FallTable rows={falls} />
          </section>
        )}

        {/* ---------- SETTINGS ---------- */}
        {section === 'settings' && (
          <section className="glass adm-card adm-setting">
            <div>
              <h3 className="ad-card-title">Public registration</h3>
              <p className="muted ad-small">
                When on, anyone can create a Caregiver or Patient account from the Register page.
                When off, the Register page refuses new accounts. Administrators can still create
                users from the Users section at any time.
              </p>
              <p className="ad-small" style={{ marginTop: 8 }}>
                Currently{' '}
                <b>{settings.public_registration ? 'on' : 'off'}</b>
              </p>
            </div>
            <button
              className={`adm-switch ${settings.public_registration ? 'on' : ''}`}
              onClick={toggleRegistration}
              disabled={busy}
              aria-pressed={settings.public_registration}
              aria-label="Toggle public registration"
            >
              <span className="adm-knob" />
            </button>
          </section>
        )}

        {/* ---------- PROFILE ---------- */}
        {section === 'profile' && (
          <div className="adm-profile-grid">
            <section className="glass adm-card">
              <div className="adm-avatar">{initials(user.full_name)}</div>
              <h3 className="ad-card-title">{user.full_name}</h3>
              <p className="muted">{user.email}</p>
              <span className="adm-badge ok">Administrator</span>
              <div className="adm-kv" style={{ marginTop: 18 }}>
                <div><span>Account ID</span><b>{user.id}</b></div>
                <div><span>Role</span><b>{user.role}</b></div>
              </div>
            </section>

            <section className="glass adm-card">
              <h3 className="ad-card-title">Change password</h3>
              <form onSubmit={changeOwnPassword}>
                <div className="field">
                  <label htmlFor="pw-new">New password</label>
                  <input
                    id="pw-new"
                    type="password"
                    placeholder="Min. 8 characters"
                    value={pwForm.password}
                    onChange={(e) => setPwForm({ ...pwForm, password: e.target.value })}
                    required
                  />
                </div>
                <div className="field">
                  <label htmlFor="pw-confirm">Confirm new password</label>
                  <input
                    id="pw-confirm"
                    type="password"
                    value={pwForm.confirm}
                    onChange={(e) => setPwForm({ ...pwForm, confirm: e.target.value })}
                    required
                  />
                </div>
                <button className="btn btn-primary" type="submit" disabled={busy}>
                  Update password
                </button>
              </form>
            </section>
          </div>
        )}
      </main>

      {modal && (modal.mode === 'create' || modal.mode === 'edit') && (
        <UserModal
          mode={modal.mode}
          target={modal.user}
          busy={busy}
          onClose={() => setModal(null)}
          onSave={saveUser}
        />
      )}

      {modal && modal.mode === 'view' && (
        <ViewModal detail={modal.detail} onClose={() => setModal(null)} />
      )}
    </div>
  );
}