import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import * as api from '../../services/api';
import useLiveMonitor from '../../hooks/useLiveMonitor';
import useRepeatingAlarm, { isWithinAlarmWindow } from '../../hooks/useRepeatingAlarm';
import useVoiceAlert from '../../hooks/useVoiceAlert';
import { playAlertTone } from '../../utils/alertTone';
import { speakAlert, voiceNote } from '../../utils/voiceAlert';
import { locationText, mapLink } from '../../utils/location';
import ThemeToggle from '../../components/ThemeToggle';
import AlertBanner from '../../components/AlertBanner';

const HISTORY_MS = 5000;
const LANG_KEY = 'caregiver_voice_language';
const SPEAK_KEY = 'caregiver_speak_alerts';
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

// Calls the patient's saved number, or shows that none is saved
function CallButton({ phone }) {
  if (!phone) {
    return (
      <button className="btn btn-sm cg-danger" disabled title="No phone number saved">
        No phone saved
      </button>
    );
  }
  return (
    <a className="btn btn-sm cg-danger" href={`tel:${phone}`} title={phone}>
      Call patient
    </a>
  );
}

// Shows time, place and coordinates, with a map link when coordinates exist
function LocationLine({ time, place, latitude, longitude }) {
  const hasMap = latitude != null && longitude != null;
  return (
    <p className="muted cg-small">
      {formatTime(time)} · {locationText(place, latitude, longitude)}
      {hasMap && (
        <>
          {' · '}
          <a href={mapLink(latitude, longitude)} target="_blank" rel="noreferrer">
            Open map
          </a>
        </>
      )}
    </p>
  );
}

// One live card per patient. Each card opens its own feed.
function PatientCard({ patient, lastFall }) {
  const { status: live, connected } = useLiveMonitor(patient.id);
  const running = Boolean(live?.running);
  const alerting = live?.fall_state === 'Fall Detected';

  return (
    <section className="glass cg-card">
      <div className="cg-patient-head">
        <div className="cg-avatar">{initials(patient.full_name)}</div>
        <div>
          <b>{patient.full_name}</b>
          <p className="muted cg-small">{patient.email}</p>
        </div>
      </div>

      <span className="pill">
        <span className={`dot ${alerting ? 'alert' : connected ? '' : 'off'}`} />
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
        <span className="muted">{lastFall ? formatTime(lastFall.detected_at) : 'None'}</span>
      </div>
    </section>
  );
}

export default function CaregiverDashboard() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const [patients, setPatients] = useState([]);
  const [falls, setFalls] = useState([]);
  const [requests, setRequests] = useState([]);
  const [phones, setPhones] = useState({});
  const [filter, setFilter] = useState('all');
  const [error, setError] = useState('');
  const [phone, setPhone] = useState('');
  const [phoneMsg, setPhoneMsg] = useState('');
  const [language, setLanguage] = useState(
    () => localStorage.getItem(LANG_KEY) || 'Amharic'
  );
  const [speakOn, setSpeakOn] = useState(() => localStorage.getItem(SPEAK_KEY) !== '0');
  const [testNote, setTestNote] = useState('');

  // Last count of open requests, so a new request plays the tone once
  const seenRequests = useRef(null);

  const loadData = useCallback(async () => {
    try {
      const [list, openRequests, contacts] = await Promise.all([
        api.getAssignedPatients(),
        api.getOpenAssistance(),
        api.getCaregiverContacts(),
      ]);

      const fallLists = await Promise.all(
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
      );

      setPatients(list);
      setFalls(fallLists.flat().sort((a, b) => b.detected_at.localeCompare(a.detected_at)));
      setRequests(openRequests);
      setPhones(Object.fromEntries(contacts.map((c) => [c.id, c.phone])));
      setError('');
    } catch (err) {
      setError(err.message);
    }
  }, []);

  useEffect(() => {
    loadData();
    const timer = setInterval(loadData, HISTORY_MS);
    return () => clearInterval(timer);
  }, [loadData]);

  // Load the caregiver's own phone number once
  useEffect(() => {
    api.getProfile()
      .then((me) => setPhone(me.phone || ''))
      .catch(() => {});
  }, []);

  // Play the tone when a new assistance request arrives (not on first load)
  useEffect(() => {
    if (seenRequests.current !== null && requests.length > seenRequests.current) {
      playAlertTone();
    }
    seenRequests.current = requests.length;
  }, [requests]);

  const pendingFall = useMemo(
    () => falls.find((fall) => !fall.acknowledged_at) || null,
    [falls]
  );

  // Ring until every recent fall and request is acknowledged
  const alarmActive =
    requests.some((r) => isWithinAlarmWindow(r.created_at)) ||
    falls.some((f) => !f.acknowledged_at && isWithinAlarmWindow(f.detected_at));

  useRepeatingAlarm(alarmActive);

  // Spoken and on-screen alert: a request takes priority over a fall
  const voiceKind = requests.length > 0 ? 'request' : pendingFall ? 'fall' : null;
  const voiceName =
    requests.length > 0
      ? requests[0].patient_name
      : pendingFall
        ? pendingFall.patient_name
        : '';

  const voiceStatus = useVoiceAlert({
    enabled: speakOn,
    language,
    kind: voiceKind,
    name: voiceName,
  });

  const visibleFalls = useMemo(
    () =>
      filter === 'all'
        ? falls
        : falls.filter((fall) => String(fall.patient_id) === filter),
    [falls, filter]
  );

  const lastFallFor = (patientId) =>
    falls.find((fall) => fall.patient_id === patientId) || null;

  const acknowledgeFall = async (fallId) => {
    try {
      await api.acknowledgeFall(fallId);
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const acknowledgeRequest = async (requestId) => {
    try {
      await api.acknowledgeAssistance(requestId);
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const savePhone = async (e) => {
    e.preventDefault();
    setPhoneMsg('');
    try {
      const saved = await api.savePhone(phone);
      setPhone(saved.phone || '');
      setPhoneMsg('Phone number saved.');
    } catch (err) {
      setPhoneMsg(err.message);
    }
  };

  const changeLanguage = (e) => {
    setLanguage(e.target.value);
    localStorage.setItem(LANG_KEY, e.target.value);
  };

  const toggleSpeak = () => {
    const next = !speakOn;
    setSpeakOn(next);
    localStorage.setItem(SPEAK_KEY, next ? '1' : '0');
  };

    const testVoice = async () => {
    setTestNote('Playing…');
    const result = await speakAlert(language, 'fall', user.full_name);
    setTestNote(voiceNote(result, language) || 'Playing a test alert.');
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
          <AlertBanner language={language} kind={voiceKind} name={voiceName} />

          {pendingFall ? (
            <div className="cg-alertbar" role="alert">
              <div className="cg-alert-info">
                <span className="dot alert" />
                <div>
                  <b className="cg-alert-title">
                    Possible fall · {pendingFall.patient_name}
                  </b>
                  <p className="muted cg-small">{pendingFall.fall_type}</p>
                  <LocationLine
                    time={pendingFall.detected_at}
                    place={pendingFall.place_label}
                    latitude={pendingFall.latitude}
                    longitude={pendingFall.longitude}
                  />
                </div>
              </div>
              <div className="cg-actions">
                <CallButton phone={phones[pendingFall.patient_id]} />
                <button
                  className="btn btn-sm btn-primary"
                  onClick={() => acknowledgeFall(pendingFall.id)}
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

          {requests.length > 0 && (
            <section className="glass cg-assist" role="alert">
              <h3 style={{ marginBottom: 6 }}>Assistance requested</h3>
              {requests.map((r) => (
                <div className="cg-event" key={r.id}>
                  <div>
                    <span>{r.patient_name} asked for help</span>
                    <LocationLine
                      time={r.created_at}
                      place={r.place_label}
                      latitude={r.latitude}
                      longitude={r.longitude}
                    />
                  </div>
                  <div className="cg-event-right">
                    <CallButton phone={r.patient_phone} />
                    <button
                      className="btn btn-sm btn-primary"
                      onClick={() => acknowledgeRequest(r.id)}
                    >
                      Acknowledge
                    </button>
                  </div>
                </div>
              ))}
            </section>
          )}
        </div>

        <div className="cg-grid3" id="patients">
          {patients.map((p) => (
            <PatientCard key={p.id} patient={p} lastFall={lastFallFor(p.id)} />
          ))}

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
                  <LocationLine
                    time={fall.detected_at}
                    place={fall.place_label}
                    latitude={fall.latitude}
                    longitude={fall.longitude}
                  />
                </div>
                <div className="cg-event-right">
                  <span className={`tag2 ${fall.acknowledged_at ? 't-ok' : 't-fall'}`}>
                    {fall.acknowledged_at ? 'Seen' : 'Fall'}
                  </span>
                  {!fall.acknowledged_at && (
                    <button className="btn btn-sm" onClick={() => acknowledgeFall(fall.id)}>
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
                <button className="pill pill-btn" onClick={toggleSpeak}>
                  <span className={`dot ${speakOn ? '' : 'off'}`} />
                  {speakOn ? 'On' : 'Off'}
                </button>
              </div>

              {speakOn && voiceStatus && (
                <p className="muted cg-small" style={{ marginTop: 8 }}>{voiceStatus}</p>
              )}

              <div className="cg-row" style={{ borderBottom: 0 }}>
                <span>SMS fallback after 30s</span>
                <span className="pill">Not connected</span>
              </div>

              <div style={{ marginTop: 12, display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                <button className="btn btn-sm" onClick={testVoice}>Test voice</button>
                {testNote && <span className="muted cg-small">{testNote}</span>}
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

              <form onSubmit={savePhone} style={{ marginTop: 16 }}>
                <div className="field">
                  <label htmlFor="cg-phone">Your phone number</label>
                  <input
                    id="cg-phone"
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    placeholder="+251 911 234 567"
                  />
                </div>
                <button className="btn btn-sm btn-primary" type="submit">Save phone</button>
                {phoneMsg && (
                  <p className="muted" style={{ fontSize: 13, marginTop: 10 }}>{phoneMsg}</p>
                )}
              </form>
            </section>
          </div>
        </div>
      </main>
    </div>
  );
}