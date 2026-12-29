import React, { useState, useRef, useEffect } from 'react';
import { Link, NavLink, useNavigate, useLocation } from 'react-router-dom';
import { User, Bookmark, LogOut, Settings, Info, Compass, ChevronDown, Camera, Menu, X } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useSavedJourneys } from '../context/SavedJourneysContext';
import RoutezaLogo from './RoutezaLogo';

export default function RoutezaNavbar() {
  const { user, logout } = useAuth();
  const { savedJourneys } = useSavedJourneys();
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const dropdownRef = useRef(null);
  const navigate = useNavigate();
  const location = useLocation();

  // Close dropdown on outside click
  useEffect(() => {
    function handleClickOutside(e) {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target)) {
        setDropdownOpen(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Automatically close mobile menu on route change
  useEffect(() => {
    setMobileMenuOpen(false);
    setDropdownOpen(false);
  }, [location.pathname]);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const userInitial = user?.name ? user.name.charAt(0).toUpperCase() : 'U';

  return (
    <header className="routeza-navbar">
      <div className="navbar-container content-container">
        {/* Brand Logo */}
        <Link to="/app" className="nav-brand-link">
          <RoutezaLogo size="default" />
        </Link>

        {/* Center Navigation Links (Desktop) */}
        <nav className="nav-menu">
          <NavLink
            to="/app"
            className={({ isActive }) => `nav-menu-link ${isActive ? 'active-link' : ''}`}
          >
            <Compass size={15} />
            <span>Plan Journey</span>
          </NavLink>

          <NavLink
            to="/signboard"
            className={({ isActive }) => `nav-menu-link ${isActive ? 'active-link' : ''}`}
          >
            <Camera size={15} />
            <span>Signboard OCR</span>
          </NavLink>

          <NavLink
            to="/saved"
            className={({ isActive }) => `nav-menu-link ${isActive ? 'active-link' : ''}`}
          >
            <Bookmark size={15} />
            <span>Saved</span>
            {savedJourneys.length > 0 && (
              <span className="saved-counter-badge">{savedJourneys.length}</span>
            )}
          </NavLink>

          <NavLink
            to="/about"
            className={({ isActive }) => `nav-menu-link ${isActive ? 'active-link' : ''}`}
          >
            <Info size={15} />
            <span>About</span>
          </NavLink>
        </nav>

        {/* Right Action Area */}
        <div className="navbar-right-cluster">
          {/* User Avatar Dropdown */}
          <div className="nav-user-area" ref={dropdownRef}>
            <button
              type="button"
              className="user-avatar-trigger"
              onClick={() => setDropdownOpen(!dropdownOpen)}
              aria-expanded={dropdownOpen}
              aria-label="User account menu"
            >
              <div className="user-avatar-circle">
                {userInitial}
              </div>
              <span className="user-firstname-label">{user?.name?.split(' ')[0] || 'Account'}</span>
              <ChevronDown size={14} className={`dropdown-arrow ${dropdownOpen ? 'rotated' : ''}`} />
            </button>

            {dropdownOpen && (
              <div className="user-dropdown-popover">
                <div className="popover-user-info">
                  <span className="popover-user-name">{user?.name || 'Transit Commuter'}</span>
                  <span className="popover-user-email">{user?.email || 'traveler@routeza.com'}</span>
                </div>

                <div className="popover-menu-divider" />

                <Link
                  to="/profile"
                  className="popover-item"
                  onClick={() => setDropdownOpen(false)}
                >
                  <User size={15} />
                  <span>Profile</span>
                </Link>

                <Link
                  to="/saved"
                  className="popover-item"
                  onClick={() => setDropdownOpen(false)}
                >
                  <Bookmark size={15} />
                  <span>Saved Journeys</span>
                  <span className="popover-badge">{savedJourneys.length}</span>
                </Link>

                <Link
                  to="/profile"
                  className="popover-item"
                  onClick={() => setDropdownOpen(false)}
                >
                  <Settings size={15} />
                  <span>Settings</span>
                </Link>

                <div className="popover-menu-divider" />

                <button
                  type="button"
                  className="popover-item item-logout"
                  onClick={handleLogout}
                >
                  <LogOut size={15} />
                  <span>Log out</span>
                </button>
              </div>
            )}
          </div>

          {/* Mobile Hamburger Toggle */}
          <button
            type="button"
            className="mobile-hamburger-btn"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            aria-label={mobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
            aria-expanded={mobileMenuOpen}
          >
            {mobileMenuOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>
      </div>

      {/* Mobile Drawer Dropdown Menu */}
      {mobileMenuOpen && (
        <div className="mobile-nav-drawer">
          <NavLink
            to="/app"
            className={({ isActive }) => `mobile-drawer-link ${isActive ? 'active-link' : ''}`}
            onClick={() => setMobileMenuOpen(false)}
          >
            <Compass size={17} />
            <span>Plan Journey</span>
          </NavLink>

          <NavLink
            to="/signboard"
            className={({ isActive }) => `mobile-drawer-link ${isActive ? 'active-link' : ''}`}
            onClick={() => setMobileMenuOpen(false)}
          >
            <Camera size={17} />
            <span>Signboard OCR</span>
          </NavLink>

          <NavLink
            to="/saved"
            className={({ isActive }) => `mobile-drawer-link ${isActive ? 'active-link' : ''}`}
            onClick={() => setMobileMenuOpen(false)}
          >
            <Bookmark size={17} />
            <span>Saved Journeys</span>
            {savedJourneys.length > 0 && (
              <span className="saved-counter-badge" style={{ marginLeft: 'auto' }}>
                {savedJourneys.length}
              </span>
            )}
          </NavLink>

          <NavLink
            to="/about"
            className={({ isActive }) => `mobile-drawer-link ${isActive ? 'active-link' : ''}`}
            onClick={() => setMobileMenuOpen(false)}
          >
            <Info size={17} />
            <span>About</span>
          </NavLink>

          <div style={{ height: '1px', background: 'var(--color-border)', margin: '0.4rem 0' }} />

          <NavLink
            to="/profile"
            className={({ isActive }) => `mobile-drawer-link ${isActive ? 'active-link' : ''}`}
            onClick={() => setMobileMenuOpen(false)}
          >
            <User size={17} />
            <span>Profile & Settings</span>
          </NavLink>
        </div>
      )}
    </header>
  );
}
