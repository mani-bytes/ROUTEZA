import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Eye, EyeOff, ArrowRight, Check, AlertCircle } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import RoutezaLogo from '../components/RoutezaLogo';

export default function SignupPage() {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [agreed, setAgreed] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [confirmationSent, setConfirmationSent] = useState(false);

  const { signup } = useAuth();
  const navigate = useNavigate();

  // Simple password strength calculation
  const getPasswordStrength = (pwd) => {
    if (!pwd) return { score: 0, label: 'None', color: '#DCE8E5' };
    if (pwd.length < 6) return { score: 1, label: 'Too short', color: '#EF4444' };
    let score = 1;
    if (pwd.length >= 8) score++;
    if (/[A-Z]/.test(pwd) || /[0-9]/.test(pwd)) score++;
    if (/[^A-Za-z0-9]/.test(pwd)) score++;

    if (score === 2) return { score: 2, label: 'Fair', color: '#F59E0B' };
    if (score === 3) return { score: 3, label: 'Good', color: '#0F766E' };
    return { score: 4, label: 'Strong', color: '#34D399' };
  };

  const strength = getPasswordStrength(password);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (!name.trim()) {
      setError('Please provide your full name.');
      return;
    }

    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailRegex.test(email.trim())) {
      setError('Please provide a valid email address.');
      return;
    }

    if (password.length < 6) {
      setError('Password must contain at least 6 characters.');
      return;
    }

    if (password !== confirmPassword) {
      setError('Passwords do not match. Please re-enter.');
      return;
    }

    if (!agreed) {
      setError('Please accept the Terms of Service to continue.');
      return;
    }

    setIsSubmitting(true);
    try {
      const result = await signup(name, email, password, phone);
      if (result?.emailConfirmationRequired) {
        setConfirmationSent(true);
      } else {
        navigate('/app', { replace: true });
      }
    } catch (err) {
      setError(err.message || 'Unable to create account.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="auth-split-layout">
      {/* LEFT: Branding Pane */}
      <div className="auth-brand-pane">
        <div className="auth-brand-content">
          <RoutezaLogo size="large" inverted={true} />

          <div className="auth-brand-statement">
            <h1 className="brand-statement-heading">
              Join ROUTEZA.<br />
              Commute with certainty.
            </h1>
            <p className="brand-statement-desc">
              Create an account to personalize multi-criteria route recommendations,
              save your daily commute corridors, and explore district-wide public transit.
            </p>
          </div>

          <div className="auth-features-preview">
            <div className="auth-feature-row">
              <span className="feature-check-dot">✓</span>
              <span>Intelligent multi-criteria optimization</span>
            </div>
            <div className="auth-feature-row">
              <span className="feature-check-dot">✓</span>
              <span>Direct access to 610 rural & urban transit locations</span>
            </div>
            <div className="auth-feature-row">
              <span className="feature-check-dot">✓</span>
              <span>Bookmark favorite journeys for 1-click planning</span>
            </div>
          </div>

          <div className="auth-brand-footer">
            <span>© 2026 ROUTEZA Navigation Inc.</span>
            <span>All transit routes verified & AI-estimated</span>
          </div>
        </div>
      </div>

      {/* RIGHT: Signup Form Pane */}
      <div className="auth-form-pane">
        <div className="auth-card-box signup-card-box">
          <div className="auth-mobile-header">
            <RoutezaLogo size="default" />
          </div>

          <div className="auth-card-header">
            <h2 className="auth-card-title">Create your ROUTEZA account</h2>
            <p className="auth-card-subtitle">Fast, intelligent transit navigation in seconds.</p>
          </div>

          {error && (
            <div className="auth-error-banner" role="alert">
              <AlertCircle size={15} style={{ flexShrink: 0 }} />
              <span>{error}</span>
            </div>
          )}

          {confirmationSent ? (
            <div style={{ textAlign: 'center', padding: '2.5rem 1rem' }}>
              <div style={{ width: '52px', height: '52px', borderRadius: '50%', background: '#E6F4F1', color: '#0F766E', display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto 1.25rem' }}>
                <Check size={28} />
              </div>
              <h3 style={{ fontSize: '1.25rem', fontWeight: 600, color: '#134E4A', marginBottom: '0.75rem' }}>
                Verify your email address
              </h3>
              <p style={{ color: '#4B5563', fontSize: '0.925rem', lineHeight: 1.5, marginBottom: '1.75rem' }}>
                A confirmation link has been sent to <strong>{email}</strong>. Please check your inbox and click the verification link to activate your ROUTEZA account.
              </p>
              <Link to="/login" className="btn-primary-auth" style={{ textDecoration: 'none', display: 'inline-flex', justifyContent: 'center', width: '100%' }}>
                Go to Login
              </Link>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="auth-form-fields">
            <div className="form-group">
              <label className="form-label" htmlFor="signup-name">
                Full Name
              </label>
              <input
                id="signup-name"
                type="text"
                className="form-input"
                placeholder="e.g. Anand Kumar"
                value={name}
                onChange={(e) => setName(e.target.value)}
                autoComplete="name"
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="signup-email">
                Email address
              </label>
              <input
                id="signup-email"
                type="email"
                className="form-input"
                placeholder="anand@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                autoComplete="email"
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="signup-phone">
                Phone Number <span className="label-optional">(Optional)</span>
              </label>
              <input
                id="signup-phone"
                type="tel"
                className="form-input"
                placeholder="+91 98400 12345"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                autoComplete="tel"
              />
            </div>

            <div className="form-row-two">
              <div className="form-group">
                <label className="form-label" htmlFor="signup-password">
                  Password
                </label>
                <div className="password-input-wrapper">
                  <input
                    id="signup-password"
                    type={showPassword ? 'text' : 'password'}
                    className="form-input password-input"
                    placeholder="Min 6 characters"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    autoComplete="new-password"
                    required
                  />
                  <button
                    type="button"
                    className="password-toggle-btn"
                    onClick={() => setShowPassword(!showPassword)}
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                  >
                    {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                  </button>
                </div>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="signup-confirm-password">
                  Confirm Password
                </label>
                <input
                  id="signup-confirm-password"
                  type={showPassword ? 'text' : 'password'}
                  className="form-input"
                  placeholder="Repeat password"
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  autoComplete="new-password"
                  required
                />
              </div>
            </div>

            {/* Password strength indicator */}
            {password && (
              <div className="password-strength-container">
                <div className="strength-bars">
                  {[1, 2, 3, 4].map((step) => (
                    <div
                      key={step}
                      className="strength-bar-unit"
                      style={{
                        backgroundColor: step <= strength.score ? strength.color : '#E5E7EB'
                      }}
                    />
                  ))}
                </div>
                <span className="strength-label" style={{ color: strength.color }}>
                  Strength: {strength.label}
                </span>
              </div>
            )}

            {/* Terms checkbox */}
            <div className="terms-checkbox-row">
              <input
                id="signup-terms"
                type="checkbox"
                className="custom-checkbox"
                checked={agreed}
                onChange={(e) => setAgreed(e.target.checked)}
                required
              />
              <label htmlFor="signup-terms" className="terms-label">
                I agree to the <Link to="/about" className="form-text-link">Terms of Service</Link> and <Link to="/about" className="form-text-link">Privacy Policy</Link>
              </label>
            </div>

            <button
              type="submit"
              className="btn-primary-auth"
              disabled={isSubmitting}
            >
              {isSubmitting ? (
                <div className="routeza-spinner-sm" />
              ) : (
                <>
                  <span>Create account</span>
                  <ArrowRight size={16} />
                </>
              )}
            </button>
          </form>
          )}

          <div className="auth-card-footer">
            <span>Already have an account?</span>
            <Link to="/login" className="auth-switch-link">
              Log in
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
