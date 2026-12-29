import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { User, Mail, Phone, Bookmark, Shield, LogOut, Check, Edit2 } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useSavedJourneys } from '../context/SavedJourneysContext';

export default function ProfilePage() {
  const { user, logout, updateProfile } = useAuth();
  const { savedJourneys } = useSavedJourneys();
  const navigate = useNavigate();

  const [isEditing, setIsEditing] = useState(false);
  const [name, setName] = useState(user?.name || '');
  const [phone, setPhone] = useState(user?.phone || '');
  const [preference, setPreference] = useState(user?.defaultPreference || 'Fastest');
  const [savedSuccess, setSavedSuccess] = useState(false);

  const handleSaveProfile = (e) => {
    e.preventDefault();
    updateProfile({
      name,
      phone,
      defaultPreference: preference
    });
    setIsEditing(false);
    setSavedSuccess(true);
    setTimeout(() => setSavedSuccess(false), 2500);
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="routeza-profile-page">
      <div className="content-container">
        <div className="profile-wrapper-card">
          {/* Profile Header */}
          <div className="profile-header-strip">
            <div className="profile-avatar-large">
              {user?.name ? user.name.charAt(0).toUpperCase() : 'U'}
            </div>
            <div className="profile-header-info">
              <h1 className="profile-full-name">{user?.name || 'Transit Commuter'}</h1>
              <span className="profile-email-badge">{user?.email || 'traveler@routeza.com'}</span>
            </div>

            <button
              type="button"
              className="btn-edit-profile-toggle"
              onClick={() => setIsEditing(!isEditing)}
            >
              <Edit2 size={14} />
              <span>{isEditing ? 'Cancel' : 'Edit profile'}</span>
            </button>
          </div>

          {savedSuccess && (
            <div className="profile-saved-banner">
              <Check size={16} />
              <span>Profile preferences successfully updated.</span>
            </div>
          )}

          {/* Profile Details or Edit Form */}
          {!isEditing ? (
            <div className="profile-info-grid">
              <div className="profile-detail-cell">
                <span className="detail-label">Full Name</span>
                <span className="detail-value">{user?.name || 'Not provided'}</span>
              </div>

              <div className="profile-detail-cell">
                <span className="detail-label">Email Address</span>
                <span className="detail-value">{user?.email || 'Not provided'}</span>
              </div>

              <div className="profile-detail-cell">
                <span className="detail-label">Phone Number</span>
                <span className="detail-value">{user?.phone || 'Not provided'}</span>
              </div>

              <div className="profile-detail-cell">
                <span className="detail-label">Default Commute Preference</span>
                <span className="detail-value preference-tag">{user?.defaultPreference || 'Fastest'}</span>
              </div>

              <div className="profile-detail-cell">
                <span className="detail-label">Saved Journeys</span>
                <span className="detail-value">{savedJourneys.length} Bookmarked</span>
              </div>

              <div className="profile-detail-cell">
                <span className="detail-label">Member Since</span>
                <span className="detail-value">{user?.joinedDate || 'October 2026'}</span>
              </div>
            </div>
          ) : (
            <form onSubmit={handleSaveProfile} className="profile-edit-form">
              <div className="form-group">
                <label className="form-label" htmlFor="edit-name">Full Name</label>
                <input
                  id="edit-name"
                  type="text"
                  className="form-input"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  required
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="edit-phone">Phone Number</label>
                <input
                  id="edit-phone"
                  type="tel"
                  className="form-input"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="edit-pref">Preferred Default Route Criterion</label>
                <select
                  id="edit-pref"
                  className="form-input select-input"
                  value={preference}
                  onChange={(e) => setPreference(e.target.value)}
                >
                  <option value="Fastest">Fastest (Minimum travel time)</option>
                  <option value="Cheapest">Cheapest (Lowest fare)</option>
                  <option value="Least Waiting">Least Waiting (Shortest dwell)</option>
                  <option value="Fewest Transfers">Fewest Transfers (Direct bus)</option>
                  <option value="Balanced">Balanced (Multi-criteria optimal)</option>
                </select>
              </div>

              <div className="profile-edit-actions">
                <button type="submit" className="btn-primary-auth">
                  Save Changes
                </button>
              </div>
            </form>
          )}

          {/* Profile Danger / Logout Footer */}
          <div className="profile-actions-footer">
            <div className="security-notice-strip">
              <Shield size={15} color="var(--color-secondary-teal)" />
              <span>Your session token is encrypted and securely stored for instant access.</span>
            </div>

            <button
              type="button"
              className="btn-profile-logout"
              onClick={handleLogout}
            >
              <LogOut size={15} />
              <span>Log out</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
