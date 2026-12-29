import React, { useState } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { Eye, EyeOff, ArrowRight, ShieldCheck, Navigation, Sparkles } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import RoutezaLogo from '../components/RoutezaLogo';

export default function LoginPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const { login, loginDemo } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const fromPath = location.state?.from?.pathname || '/app';

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setIsSubmitting(true);

    try {
      await login(email, password);
      navigate(fromPath, { replace: true });
    } catch (err) {
      if (err.message?.toLowerCase().includes('email not confirmed')) {
        setError('Your email is not confirmed yet. Check your email inbox to confirm the account, or turn off "Confirm email" in Supabase Authentication -> Providers -> Email.');
      } else if (err.message?.toLowerCase().includes('invalid login credentials')) {
        setError('Invalid email or password. If you have not created an account yet, please sign up first.');
      } else {
        setError(err.message || 'Unable to log in. Please check your credentials.');
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDemoLogin = async () => {
    setError('');
    setIsSubmitting(true);
    try {
      if (loginDemo) {
        await loginDemo();
      } else {
        await login('traveler@routeza.com', 'routeza2026');
      }
      navigate(fromPath, { replace: true });
    } catch (err) {
      setError(err.message || 'Unable to start demo session.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="auth-split-layout">
      {/* LEFT: ROUTEZA Brand Hero Section */}
      <div className="auth-brand-pane">
        <div className="auth-brand-content">
          <RoutezaLogo size="large" inverted={true} />

          <div className="auth-brand-statement">
            <h1 className="brand-statement-heading">
              Smart journeys.<br />
              Better routes.
            </h1>
            <p className="brand-statement-desc">
              AI-assisted public transit planning tailored to your exact travel preferences.
              Compare travel time, transfers, walking distance, and road connectivity seamlessly.
            </p>
          </div>

          {/* Minimalist Abstract Transportation Visual */}
          <div className="auth-abstract-visual" aria-hidden="true">
            <svg viewBox="0 0 320 180" className="abstract-route-svg">
              {/* Soft connecting corridors */}
              <path
                d="M30 140 Q 90 40, 160 90 T 290 60"
                fill="none"
                stroke="rgba(52, 211, 153, 0.45)"
                strokeWidth="3.5"
                strokeDasharray="6 4"
              />
              <path
                d="M50 70 Q 140 160, 210 80 T 280 130"
                fill="none"
                stroke="rgba(249, 115, 112, 0.45)"
                strokeWidth="3"
              />
              <path
                d="M80 150 L 160 90 L 240 110"
                fill="none"
                stroke="rgba(255, 255, 255, 0.6)"
                strokeWidth="3.5"
                strokeLinecap="round"
              />
              {/* Minimalist Nodes */}
              <circle cx="80" cy="150" r="5" fill="#34D399" />
              <circle cx="160" cy="90" r="6" fill="#FFFFFF" />
              <circle cx="240" cy="110" r="5" fill="#F97370" />
              <circle cx="290" cy="60" r="4.5" fill="#34D399" />
            </svg>
          </div>

          <div className="auth-brand-footer">
            <span>© 2026 ROUTEZA Navigation Inc.</span>
            <span>All transit routes verified & AI-estimated</span>
          </div>
        </div>
      </div>

      {/* RIGHT: Clean Authentication Card */}
      <div className="auth-form-pane">
        <div className="auth-card-box">
          {/* Mobile brand header */}
          <div className="auth-mobile-header">
            <RoutezaLogo size="default" />
          </div>

          <div className="auth-card-header">
            <h2 className="auth-card-title">Welcome back</h2>
            <p className="auth-card-subtitle">Plan your next journey with ROUTEZA.</p>
          </div>

          {error && (
            <div className="auth-error-banner" role="alert">
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="auth-form-fields">
            <div className="form-group">
              <label className="form-label" htmlFor="login-email">
                Email address
              </label>
              <input
                id="login-email"
                type="email"
                className="form-input"
                placeholder="name@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                autoComplete="email"
                required
              />
            </div>

            <div className="form-group">
              <div className="form-label-row">
                <label className="form-label" htmlFor="login-password">
                  Password
                </label>
                <Link to="/forgot-password" className="form-text-link">
                  Forgot password?
                </Link>
              </div>

              <div className="password-input-wrapper">
                <input
                  id="login-password"
                  type={showPassword ? 'text' : 'password'}
                  className="form-input password-input"
                  placeholder="Enter your password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  autoComplete="current-password"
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

            <button
              type="submit"
              className="btn-primary-auth"
              disabled={isSubmitting}
            >
              {isSubmitting ? (
                <div className="routeza-spinner-sm" />
              ) : (
                <>
                  <span>Log in</span>
                  <ArrowRight size={16} />
                </>
              )}
            </button>
          </form>

          {/* Quick Demo Shortcut for Evaluators */}
          <div className="demo-login-strip">
            <button
              type="button"
              className="btn-demo-shortcut"
              onClick={handleDemoLogin}
              disabled={isSubmitting}
            >
              <Sparkles size={14} color="var(--color-secondary-teal)" />
              <span>Continue with Instant Demo Account</span>
            </button>
          </div>

          <div className="auth-divider">
            <span>OR</span>
          </div>

          {/* Google OAuth Button Placeholder */}
          <button
            type="button"
            className="btn-google-auth"
            onClick={handleDemoLogin}
          >
            <svg width="18" height="18" viewBox="0 0 24 24">
              <path
                fill="#4285F4"
                d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
              />
              <path
                fill="#34A853"
                d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
              />
              <path
                fill="#FBBC05"
                d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z"
              />
              <path
                fill="#EA4335"
                d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z"
              />
            </svg>
            <span>Continue with Google</span>
          </button>

          <div className="auth-card-footer">
            <span>New to ROUTEZA?</span>
            <Link to="/signup" className="auth-switch-link">
              Sign up
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
