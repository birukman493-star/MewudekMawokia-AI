import { useState } from 'react';
import { Link, Navigate, useLocation } from 'react-router-dom';
import { useAuth, ROLE_HOME } from '../context/AuthContext';
import * as api from '../services/api';

export default function Login() {
  const { user, loading } = useAuth();
  const location = useLocation();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  // Already signed in: go straight to the dashboard for the saved role
  if (!loading && user) {
    return <Navigate to={ROLE_HOME[user.role] || '/'} replace />;
  }

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);

    try {
      // The server returns the token and the user, including the role from the database
      const { token, user: signedIn } = await api.login(email.trim(), password);

      const destination = ROLE_HOME[signedIn.role];
      if (!destination) {
        setError(`Unknown role in database: "${signedIn.role}"`);
        setSubmitting(false);
        return;
      }

      localStorage.setItem('token', token);

      // Full page load: the dashboard reads the saved token and role
      window.location.assign(destination);
    } catch (err) {
      setError(err.message);
      setSubmitting(false);
    }
  };

  return (
    <div className="auth">
      <div className="glass auth-card">
        <div className="auth-head">
          <div className="logo">SafeMotion <span>AI</span></div>
          <p>Log in to your account</p>
        </div>

        {location.state?.registered && (
          <p className="form-success">Account created. Logging you in…</p>
        )}
        {location.state?.reset && (
          <p className="form-success">Password updated. Log in with your new password.</p>
        )}

        <form onSubmit={handleSubmit}>
          <div className="field">
            <label htmlFor="email">Email</label>
            <input
              id="email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>

          <div className="field">
            <label htmlFor="password">Password</label>
            <input
              id="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </div>

          <p className="auth-forgot">
            <Link to="/forgot-password">Forgot password?</Link>
          </p>

          {error && <p className="form-error">{error}</p>}

          <button className="btn btn-primary btn-block" type="submit" disabled={submitting}>
            {submitting ? 'Logging in…' : 'Log in'}
          </button>
        </form>

        <p className="auth-switch">
          New here? <Link to="/register">Create an account</Link>
        </p>
      </div>
    </div>
  );
}