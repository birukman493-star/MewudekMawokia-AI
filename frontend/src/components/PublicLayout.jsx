import { NavLink, Outlet } from 'react-router-dom';
import ThemeToggle from './ThemeToggle';

const LINKS = [
  { to: '/', label: 'Home', end: true },
  { to: '/about', label: 'About' },
  { to: '/contact', label: 'Contact' },
  { to: '/login', label: 'Login' },
  { to: '/register', label: 'Registration' },
];

export default function PublicLayout() {
  return (
    <>
      <header className="public-nav">
        <div className="logo">SafeMotion <span>AI</span></div>
        <nav className="public-nav-links">
          {LINKS.map((l) => (
            <NavLink key={l.to} to={l.to} end={l.end}
              className={({ isActive }) => (isActive ? 'active' : '')}>
              {l.label}
            </NavLink>
          ))}
          <ThemeToggle />
        </nav>
      </header>
      <Outlet />
    </>
  );
}