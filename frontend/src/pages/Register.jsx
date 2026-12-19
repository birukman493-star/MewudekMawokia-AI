import { useState } from 'react';
import { Navigate } from 'react-router-dom';
import * as api from '../services/api';
import { useAuth, ROLE_HOME } from '../context/AuthContext';

const ROLE_OPTIONS = [
  { value: 'caregiver', label: 'Caregiver' },
  { value: 'patient', label: 'Patient' },
];

const EMPTY = {
  fullName: '',
  email: '',
  password: '',
  confirmPassword: '',
  role: 'patient',
};

export default function Register() {
  const { user, loading } = useAuth();

  const [form, setForm] = useState(EMPTY);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  // Already signed in: go straight to the dashboard for the saved role
  if (!loading && user) {
    return <Navigate to={ROLE_HOME[user.role] || '/'} replace />;
  }

  const update = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (form.password.length < 8) {
      setError('Password must be at least 8 characters.');
      return;
    }
    if (form.password !== form.confirmPassword) {
      setError('Passwords do not match.');
      return;
    }

    setSubmitting(true);

    try {
      const email = form.email.trim();

      // 1. Create the account in the database with the chosen role
      await api.register({
        full_name: form.fullName.trim(),
        email,
        password: form.password,
        role: form.role,
      });

      // 2. Sign in with the new account, so the role comes from the database
      const { token, user: signedIn } = await api.login(email, form.password);

      const destination = ROLE_HOME[signedIn.role];
      if (!destination) {
        setError(`Unknown role in database: "${signedIn.role}"`);
        setSubmitting(false);
        return;
      }

      localStorage.setItem('token', token);

      // 3. Full page load to the dashboard for that role
      window.location.assign(destination);
    } catch (err) {
      setError(err.message);
      setSubmitting(false);
    }
  };

  return (
    <div className="auth">
      <div className="glass auth-card wide">
        <div className="auth-head">
          <div className="logo">SafeMotion <span>AI</span></div>
          <p>Create your account</p>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="field">
            <label htmlFor="fullName">Full name</label>
            <input
              id="fullName"
              value={form.fullName}
              onChange={update('fullName')}
              required
            />
          </div>

          <div className="field">
            <label htmlFor="email">Email</label>
            <input
              id="email"
              type="email"
              value={form.email}
              onChange={update('email')}
              required
            />
          </div>

          <div className="field-row">
            <div className="field">
              <label htmlFor="password">Password</label>
              <input
                id="password"
                type="password"
                placeholder="Min. 8 characters"
                value={form.password}
                onChange={update('password')}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="confirmPassword">Confirm password</label>
              <input
                id="confirmPassword"
                type="password"
                value={form.confirmPassword}
                onChange={update('confirmPassword')}
                required
              />
            </div>
          </div>

          <div className="field">
            <label htmlFor="role">Role</label>
            <select id="role" value={form.role} onChange={update('role')}>
              {ROLE_OPTIONS.map((r) => (
                <option key={r.value} value={r.value}>{r.label}</option>
              ))}
            </select>
          </div>

          {error && <p className="form-error">{error}</p>}

          <button
            className="btn btn-primary btn-block"
            type="submit"
            disabled={submitting}
          >
            {submitting ? 'Creating account…' : 'Create account'}
          </button>
        </form>

        <p className="auth-switch">
          Already registered? <a href="/login">Log in</a>
        </p>
      </div>
    </div>
  );
}