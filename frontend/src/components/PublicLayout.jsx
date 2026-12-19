import { NavLink, Outlet } from 'react-router-dom';
import ThemeToggle from './ThemeToggle';

const LINKS = [
  { to: '/', label: 'Home', end: true },
  { to: '/about', label: 'About' },
  { to: '/contact', label: 'Contact' },
];

export default function PublicLayout() {
  return (
    <>
      <header className="site-nav">
        <div className="logo site-logo">SafeMotion <span>AI</span></div>

        <nav className="site-pill">
          <div className="site-links">
            {LINKS.map((link) => (
              <NavLink
                key={link.to}
                to={link.to}
                end={link.end}
                className={({ isActive }) => (isActive ? 'site-link on' : 'site-link')}
              >
                {link.label}
              </NavLink>
            ))}
          </div>
          <ThemeToggle />
        </nav>

        <div className="site-actions">
          <NavLink to="/login" className="btn btn-sm">Login</NavLink>
          <NavLink to="/register" className="btn btn-sm btn-primary">Registration</NavLink>
        </div>
      </header>

      <Outlet />
    </>
  );
}