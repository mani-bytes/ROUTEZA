import React from 'react';
import { Link } from 'react-router-dom';
import RoutezaLogo from './RoutezaLogo';

export default function RoutezaFooter() {
  return (
    <footer className="routeza-footer">
      <div className="content-container">
        <div className="footer-main-row">
          <div className="footer-brand-side">
            <RoutezaLogo size="small" showTagline={true} />
            <p className="footer-brand-bio">
              Intelligent public transit navigation for rural and semi-urban Tamil Nadu.
              Personalized multi-criteria route optimization across all 610 district Census locations.
            </p>
          </div>

          <div className="footer-links-side">
            <div className="footer-link-group">
              <span className="footer-group-title">Navigation</span>
              <Link to="/app" className="footer-link">Plan Journey</Link>
              <Link to="/saved" className="footer-link">Saved Journeys</Link>
              <Link to="/about" className="footer-link">About ROUTEZA</Link>
            </div>

            <div className="footer-link-group">
              <span className="footer-group-title">Account</span>
              <Link to="/profile" className="footer-link">Profile & Settings</Link>
              <Link to="/login" className="footer-link">Sign In</Link>
              <Link to="/signup" className="footer-link">Create Account</Link>
            </div>
          </div>
        </div>

        <div className="footer-legal-bar">
          <div className="footer-copyright">
            © 2026 ROUTEZA Navigation Inc. All rights reserved.
          </div>
          <div className="footer-disclaimer">
            Data sourced from Census 2011, OpenStreetMap, and regional transport corridors.
            Estimates are calculated to complete rural network gaps without fabricating official timetables.
          </div>
        </div>
      </div>
    </footer>
  );
}
