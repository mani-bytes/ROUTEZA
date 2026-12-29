import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { SavedJourneysProvider } from './context/SavedJourneysContext';
import ProtectedRoute from './components/ProtectedRoute';
import RoutezaNavbar from './components/RoutezaNavbar';
import RoutezaFooter from './components/RoutezaFooter';
import RoutezaChatbot from './components/RoutezaChatbot';

const LoginPage = lazy(() => import('./pages/LoginPage'));
const SignupPage = lazy(() => import('./pages/SignupPage'));
const ForgotPasswordPage = lazy(() => import('./pages/ForgotPasswordPage'));
const AppPage = lazy(() => import('./pages/AppPage'));
const SavedPage = lazy(() => import('./pages/SavedPage'));
const ProfilePage = lazy(() => import('./pages/ProfilePage'));
const AboutPage = lazy(() => import('./pages/AboutPage'));
const SignboardPage = lazy(() => import('./pages/SignboardPage'));

function RoutezaPageFallback() {
  return (
    <div style={{ minHeight: '60vh', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: '1rem' }}>
      <div className="routeza-spinner" />
      <span style={{ fontSize: '13px', color: 'var(--color-primary-teal)', fontWeight: '600' }}>Loading Routeza...</span>
    </div>
  );
}

function AuthenticatedLayout({ children }) {
  return (
    <div className="routeza-app-layout">
      <RoutezaNavbar />
      <main className="routeza-main-body">{children}</main>
      <RoutezaFooter />
      <RoutezaChatbot />
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <SavedJourneysProvider>
        <BrowserRouter>
          <Suspense fallback={<RoutezaPageFallback />}>
            <Routes>
              {/* Public Authentication Routes */}
              <Route path="/login" element={<LoginPage />} />
              <Route path="/signup" element={<SignupPage />} />
              <Route path="/forgot-password" element={<ForgotPasswordPage />} />

              {/* Protected Core Application Routes */}
              <Route
                path="/app"
                element={
                  <ProtectedRoute>
                    <AuthenticatedLayout>
                      <AppPage />
                    </AuthenticatedLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/signboard"
                element={
                  <ProtectedRoute>
                    <AuthenticatedLayout>
                      <SignboardPage />
                    </AuthenticatedLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/saved"
                element={
                  <ProtectedRoute>
                    <AuthenticatedLayout>
                      <SavedPage />
                    </AuthenticatedLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/profile"
                element={
                  <ProtectedRoute>
                    <AuthenticatedLayout>
                      <ProfilePage />
                    </AuthenticatedLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/about"
                element={
                  <ProtectedRoute>
                    <AuthenticatedLayout>
                      <AboutPage />
                    </AuthenticatedLayout>
                  </ProtectedRoute>
                }
              />

              {/* Root & Catch-all redirection */}
              <Route path="/" element={<Navigate to="/app" replace />} />
              <Route path="*" element={<Navigate to="/app" replace />} />
            </Routes>
          </Suspense>
        </BrowserRouter>
      </SavedJourneysProvider>
    </AuthProvider>
  );
}
