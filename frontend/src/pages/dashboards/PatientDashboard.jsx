import { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import * as api from '../../services/api';
import useLiveMonitor from '../../hooks/useLiveMonitor';
import useCameraStream from '../../hooks/useCameraStream';
import useRepeatingAlarm, { isWithinAlarmWindow } from '../../hooks/useRepeatingAlarm';
import { playAlertTone } from '../../utils/alertTone';
import { getCurrentPosition } from '../../utils/location';
import ThemeToggle from '../../components/ThemeToggle';
import AlertBanner from '../../components/AlertBanner';

const HISTORY_MS = 5000;
const LANG_KEY = 'patient_language';
const SILENCED_KEY = 'patient_silenced_fall_id';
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

  const { status: live, connected, fallEvent, error: liveError } = useLiveMonitor();

  // Live camera view (selfie style, with skeleton). Runs only while monitoring.
  const running = Boolean(live?.running);
  const camera = useCameraStream(running);

  const [falls, setFalls] = useState([]);
  const [assistance, setAssistance] = useState(null);
  const [caregivers, setCaregivers] = useState([]);
  const [busy, setBusy] = useState(false);
  const [assistBusy, setAssistBusy] = useState(false);
  const [error, setError] = useState('');
  const [language, setLanguage] = useState(
    () => localStorage.getItem(LANG_KEY) || 'Amharic'
  );
  const [phone, setPhone] = useState('');
  const [phoneMsg, setPhoneMsg] = useState('');
  const [place, setPlace] = useState('');
  const [placeMsg, setPlaceMsg] = useState('');

  // The fall whose sound the patient silenced (remembered across refreshes)
  const [silencedId, setSilencedId] = useState(() => localStorage.getItem(SILENCED_KEY));

  const loadAll = useCallback(async () => {
    try {
      const [history, latest, team] = await Promise.all([
        api.getMyFalls(),
        api.getLatestAssistance(),
        api.getMyCaregivers(),
      ]);
      setFalls(history);
      setAssistance(latest);
      setCaregivers(team);
    } catch (err) {
      setError(err.message);
    }
  }, []);

  useEffect(() => {
    loadAll();
    const timer = setInterval(loadAll, HISTORY_MS);
    return () => clearInterval(timer);
  }, [loadAll]);

  // Load the saved phone and place once, so typing isn't overwritten
  useEffect(() => {
    api.getProfile()
      .then((me) => {
        setPhone(me.phone || '');
        setPlace(me.place_label || '');
      })
      .catch(() => {});
  }, []);

  // A new confirmed fall: refresh history and play the tone once
  useEffect(() => {
    if (fallEvent) {
      loadAll();
      playAlertTone();
    }
  }, [fallEvent, loadAll]);

  const fallActive = live?.fall_state === 'Fall Detected';
  const waiting = assistance?.status === 'open';

  // The newest fall the caregiver has not acknowledged yet (within 24 hours).
  // The alert stays until the caregiver acknowledges it, not until the live status resets.
  const activeFall =
    falls.find((f) => !f.acknowledged_at && isWithinAlarmWindow(f.detected_at)) || null;

  const alertOn = Boolean(activeFall) || fallActive;

  // Identify this alert so silencing applies only to this fall
  const alertId = activeFall ? String(activeFall.id) : alertOn ? 'live' : null;
  const silenced = alertId !== null && silencedId === alertId;

  // Clear the saved silence once the alert has fully ended
  useEffect(() => {
    if (!alertOn) {
      localStorage.removeItem(SILENCED_KEY);
      setSilencedId(null);
    }
  }, [alertOn]);

  // Repeating tone: runs while the alert is on and this fall is not silenced
  useRepeatingAlarm(alertOn && !silenced);

  const stopSound = () => {
    if (!alertId) return;
    localStorage.setItem(SILENCED_KEY, alertId);
    setSilencedId(alertId);
  };

  const subtitle = running
    ? `Posture: ${live.posture} · Activity: ${live.activity}`
    : 'Camera is off';

  const toggleMonitoring = async () => {
    setBusy(true);
    setError('');
    try {
      if (running) {
        await api.stopMonitoring();
      } else {
        // Ask for location only when starting, so it is saved with this session
        await api.startMonitoring(await getCurrentPosition());
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const requestHelp = async () => {
    setAssistBusy(true);
    setError('');
    try {
      setAssistance(await api.requestAssistance(await getCurrentPosition()));
    } catch (err) {
      setError(err.message);
    } finally {
      setAssistBusy(false);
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

  const savePlace = async (e) => {
    e.preventDefault();
    setPlaceMsg('');
    try {
      const saved = await api.savePlace(place);
      setPlace(saved.place_label || '');
      setPlaceMsg('Place saved.');
    } catch (err) {
      setPlaceMsg(err.message);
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
          <div className="pt-top-right">
            <span className="pill">
              <span className={`dot ${connected ? '' : 'off'}`} />
              {connected ? 'Live' : 'Offline'}
            </span>
            <ThemeToggle />
          </div>
        </div>

        <AlertBanner language={language} kind={alertOn ? 'fall' : null} name={user.full_name} />

        {alertOn && (
          <div className="pt-alert-actions">
            <button
              className="btn btn-sm"
              onClick={stopSound}
              disabled={silenced}
            >
              {silenced ? 'Alert sound stopped' : 'Stop alert sound'}
            </button>
            <span className="muted pt-alert-note">
              The alert stays on screen until your caregiver acknowledges it.
            </span>
          </div>
        )}

        {(error || liveError) && (
          <p className="form-error">{error || liveError}</p>
        )}

        <div className="pt-grid2">
          <section className="glass pt-monitor">
            <p className="eyebrow">Monitoring status</p>
            <h3 className="pt-status">{running ? 'Active' : 'Paused'}</h3>
            <p className="muted">{subtitle}</p>

            <div className="pt-cam">
              {running ? (
                <>
                  {camera.frameUrl ? (
                    <img
                      className="pt-cam-img"
                      src={camera.frameUrl}
                      alt="Your camera view"
                    />
                  ) : (
                    <span className="pt-cam-off">
                      {camera.error || 'Connecting to camera…'}
                    </span>
                  )}
                  <span className="pt-chip pt-chip-left">Mirror view</span>
                  <span className="pt-chip pt-chip-right">
                    <span className={`pt-chip-dot ${camera.connected ? '' : 'off'}`} />
                    {camera.connected
                      ? 'Camera on'
                      : camera.error
                        ? 'No video'
                        : 'Connecting…'}
                  </span>
                </>
              ) : (
                <span className="pt-cam-off">Camera is off</span>
              )}
            </div>

            <button className="pt-round" onClick={toggleMonitoring} disabled={busy}>
              {busy ? (
                'Please wait…'
              ) : running ? (
                <>Stop<br />monitoring</>
              ) : (
                <>Start<br />monitoring</>
              )}
            </button>

            <p className="muted" style={{ fontSize: 13, marginTop: 14 }}>
              Video is processed on this device.
            </p>

            {live?.error && (
              <p className="form-error" style={{ marginTop: 12 }}>{live.error}</p>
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
                Send a request to your caregiver. Your place and location are included.
              </p>
              <button
                className="btn btn-primary pt-block"
                onClick={requestHelp}
                disabled={assistBusy || waiting || caregivers.length === 0}
              >
                {waiting ? 'Request sent · waiting for caregiver' : 'Request caregiver assistance'}
              </button>

              {caregivers.length === 0 && (
                <p className="muted" style={{ fontSize: 13, marginTop: 10 }}>
                  No caregiver is assigned to you yet.
                </p>
              )}

              {assistance?.status === 'acknowledged' && !waiting && (
                <p className="muted" style={{ fontSize: 13, marginTop: 10 }}>
                  Your caregiver responded to your last request.
                </p>
              )}
            </section>

            <section className="glass">
              <h3 style={{ marginBottom: 6 }}>Your caregiver</h3>
              {caregivers.length === 0 && (
                <p className="muted" style={{ fontSize: 14 }}>Not assigned yet.</p>
              )}
              {caregivers.map((c) => (
                <div className="pt-row" key={c.id}>
                  <span>{c.full_name}</span>
                  {c.phone ? (
                    <a className="pt-call" href={`tel:${c.phone}`}>{c.phone}</a>
                  ) : (
                    <span className="muted">No phone saved</span>
                  )}
                </div>
              ))}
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
                {formatTime(fall.detected_at)} · {fall.fall_type}
                {fall.place_label ? ` · ${fall.place_label}` : ''} ·{' '}
                {fall.acknowledged_at ? 'Seen by caregiver' : 'Not yet seen'}
              </span>
              <span className="tag2 t-fall">Fall</span>
            </div>
          ))}
        </section>

        <section className="glass" id="profile" style={{ marginTop: 24, maxWidth: 520 }}>
          <h3 style={{ marginBottom: 14 }}>Profile &amp; language</h3>

          <form onSubmit={savePlace}>
            <div className="field">
              <label htmlFor="my-place">Where the camera is (for example: Home · Bedroom)</label>
              <input
                id="my-place"
                value={place}
                onChange={(e) => setPlace(e.target.value)}
                placeholder="Home · Bedroom"
              />
            </div>
            <button className="btn btn-sm btn-primary" type="submit">Save place</button>
            {placeMsg && (
              <p className="muted" style={{ fontSize: 13, marginTop: 10 }}>{placeMsg}</p>
            )}
            <p className="muted" style={{ fontSize: 12, marginTop: 10 }}>
              Your location is shared only when you press Start monitoring or Request help,
              and only with your assigned caregivers.
            </p>
          </form>

          <form onSubmit={savePhone} style={{ marginTop: 20 }}>
            <div className="field">
              <label htmlFor="my-phone">Your phone number (shown to your caregiver)</label>
              <input
                id="my-phone"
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

          <div className="field" style={{ marginTop: 20 }}>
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