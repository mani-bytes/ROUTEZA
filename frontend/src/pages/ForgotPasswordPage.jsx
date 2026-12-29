import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, CheckCircle2, Mail, ArrowRight, AlertCircle } from 'lucide-react';
import RoutezaLogo from '../components/RoutezaLogo';
import { useAuth } from '../context/AuthContext';

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState('');
  const [submitted, setSubmitted] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState('');

  const { resetPassword } = useAuth();

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!email.trim()) return;

    setError('');
    setIsSubmitting(true);
    try {
      await resetPassword(email.trim());
      setSubmitted(true);
    } catch (err) {
      setError(err.message || 'Failed to send reset email. Please try again.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="auth-single-layout">
      <div className="auth-card-box single-card-box">
        <div className="single-card-logo">
          <RoutezaLogo size="default" />
        </div>

        {!submitted ? (
          <>
            <div className="auth-card-header text-center">
              <h2 className="auth-card-title">Reset your password</h2>
              <p className="auth-card-subtitle">
                Enter your email and we'll send you a password reset link.
              </p>
            </div>

            {error && (
              <div className="auth-error-banner" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1rem', padding: '0.75rem', background: '#FEF2F2', border: '1px solid #FCA5A5', borderRadius: '8px', color: '#991B1B', fontSize: '0.875rem' }}>
                <AlertCircle size={16} />
                <span>{error}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="auth-form-fields">
              <div className="form-group">
                <label className="form-label" htmlFor="reset-email">
                  Email address
                </label>
                <input
                  id="reset-email"
                  type="email"
                  className="form-input"
                  placeholder="name@example.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                />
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
                    <span>Send reset link</span>
                    <ArrowRight size={16} />
                  </>
                )}
              </button>
            </form>
          </>
        ) : (
          <div className="reset-success-box text-center">
            <div className="reset-success-icon">
              <CheckCircle2 size={36} color="var(--color-mint)" />
            </div>
            <h3 className="auth-card-title">Check your inbox</h3>
            <p className="auth-card-subtitle">
              We have sent a password reset link to <strong>{email}</strong>.
              Please check your spam folder if it doesn't arrive within a few minutes.
            </p>

            <button
              type="button"
              className="btn-outline-auth"
              onClick={() => setSubmitted(false)}
            >
              Try another email
            </button>
          </div>
        )}

        <div className="auth-card-footer text-center">
          <Link to="/login" className="back-to-login-link">
            <ArrowLeft size={14} />
            <span>Back to login</span>
          </Link>
        </div>
      </div>
    </div>
  );
}
