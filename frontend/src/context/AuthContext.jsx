import React, { createContext, useContext, useState, useEffect } from 'react';
import { supabase, isSupabaseConfigured } from '../services/supabase';

const AuthContext = createContext(null);

const STORAGE_KEY = 'routeza_auth_session';

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  // Helper to construct a unified profile object from Supabase user and profile row
  const buildProfileFromSupabase = async (sbUser) => {
    try {
      let profileData = null;
      if (supabase) {
        const { data, error } = await supabase
          .from('profiles')
          .select('*')
          .eq('id', sbUser.id)
          .maybeSingle();

        if (!error && data) {
          profileData = data;
        }
      }

      const emailPrefix = sbUser.email ? sbUser.email.split('@')[0] : 'Traveler';
      const fallbackName = emailPrefix.charAt(0).toUpperCase() + emailPrefix.slice(1);

      return {
        id: sbUser.id,
        email: sbUser.email || '',
        name: profileData?.name || sbUser.user_metadata?.name || fallbackName,
        phone: profileData?.phone || sbUser.user_metadata?.phone || '',
        defaultPreference: profileData?.default_preference || sbUser.user_metadata?.default_preference || 'Fastest',
        joinedDate: profileData?.created_at
          ? new Date(profileData.created_at).toLocaleDateString('en-US', { month: 'long', year: 'numeric' })
          : 'October 2026',
        isSupabaseUser: true
      };
    } catch (err) {
      console.warn('Error loading Supabase profile:', err);
      return {
        id: sbUser.id,
        email: sbUser.email || '',
        name: sbUser.user_metadata?.name || 'Transit Traveler',
        phone: sbUser.user_metadata?.phone || '',
        defaultPreference: 'Fastest',
        joinedDate: 'October 2026',
        isSupabaseUser: true
      };
    }
  };

  // Initialize session on mount
  useEffect(() => {
    let subscription = null;

    if (isSupabaseConfigured && supabase) {
      // 1. Fetch current active session from Supabase
      supabase.auth.getSession().then(async ({ data: { session } }) => {
        if (session?.user) {
          const profile = await buildProfileFromSupabase(session.user);
          setUser(profile);
        } else {
          setUser(null);
        }
        setLoading(false);
      }).catch((err) => {
        console.warn('Supabase auth session fetch error:', err);
        setLoading(false);
      });

      // 2. Subscribe to auth state changes (sign in, sign out, token refresh)
      const authListener = supabase.auth.onAuthStateChange(async (event, session) => {
        if (session?.user) {
          const profile = await buildProfileFromSupabase(session.user);
          setUser(profile);
        } else {
          setUser(null);
        }
        setLoading(false);
      });
      subscription = authListener.data?.subscription;
    } else {
      // LocalStorage fallback for demo/offline use
      try {
        const stored = localStorage.getItem(STORAGE_KEY);
        if (stored) {
          setUser(JSON.parse(stored));
        }
      } catch (err) {
        console.warn('Failed to parse local auth session:', err);
        localStorage.removeItem(STORAGE_KEY);
      } finally {
        setLoading(false);
      }
    }

    return () => {
      if (subscription?.unsubscribe) {
        subscription.unsubscribe();
      }
    };
  }, []);

  // Helper to create a local offline session
  const createLocalSession = (email, name = '', phone = '+91 98400 12345') => {
    const username = email.split('@')[0];
    const displayName = name || (username.charAt(0).toUpperCase() + username.slice(1));

    const sessionUser = {
      id: `usr_${Date.now()}`,
      email: email.trim().toLowerCase(),
      name: displayName || 'Transit Traveler',
      phone: phone || '+91 98400 12345',
      defaultPreference: 'Fastest',
      joinedDate: 'October 2026',
      token: `rtz_tok_${Math.random().toString(36).substring(2)}`,
      isSupabaseUser: false
    };

    localStorage.setItem(STORAGE_KEY, JSON.stringify(sessionUser));
    setUser(sessionUser);
    return sessionUser;
  };

  // Dedicated instant demo login (guaranteed offline)
  const loginDemo = async () => {
    return createLocalSession('traveler@routeza.com', 'Demo Commuter', '+91 98400 12345');
  };

  // Login handler
  const login = async (email, password) => {
    if (!email || !password) {
      throw new Error('Please enter both email and password.');
    }

    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailRegex.test(email.trim())) {
      throw new Error('Please enter a valid email address.');
    }

    // Direct local bypass for demo traveler
    if (email.trim().toLowerCase() === 'traveler@routeza.com') {
      return loginDemo();
    }

    if (isSupabaseConfigured && supabase) {
      try {
        const { data, error } = await supabase.auth.signInWithPassword({
          email: email.trim().toLowerCase(),
          password: password,
        });

        if (error) {
          const msg = (error.message || '').toLowerCase();
          if (
            msg.includes('failed to fetch') ||
            msg.includes('network') ||
            msg.includes('load failed') ||
            error.name === 'AuthRetryableFetchError' ||
            error.status === 0
          ) {
            console.warn('Supabase auth network unreachable. Falling back to local offline session.');
            return createLocalSession(email);
          }
          throw new Error(error.message || 'Supabase authentication failed.');
        }

        if (data?.user) {
          const profile = await buildProfileFromSupabase(data.user);
          setUser(profile);
          return profile;
        }
      } catch (err) {
        // If Supabase server is unreachable, seamlessly fall back to local session
        if (
          err.name === 'TypeError' ||
          err.name === 'AuthRetryableFetchError' ||
          err.message?.toLowerCase().includes('failed to fetch') ||
          err.message?.toLowerCase().includes('network') ||
          err.message?.toLowerCase().includes('load failed')
        ) {
          console.warn('Supabase auth server unreachable. Falling back to local offline session.');
          return createLocalSession(email);
        }
        throw err;
      }
    } else {
      return createLocalSession(email);
    }
  };

  // Signup handler
  const signup = async (name, email, password, phone = '') => {
    if (!name?.trim()) throw new Error('Please provide your full name.');
    if (!email?.trim()) throw new Error('Please provide a valid email.');
    if (!password || password.length < 6) throw new Error('Password must be at least 6 characters.');

    if (isSupabaseConfigured && supabase) {
      try {
        const { data, error } = await supabase.auth.signUp({
          email: email.trim().toLowerCase(),
          password: password,
          options: {
            data: {
              name: name.trim(),
              phone: phone.trim() || '',
              default_preference: 'Fastest'
            }
          }
        });

        if (error) {
          const msg = (error.message || '').toLowerCase();
          if (
            msg.includes('failed to fetch') ||
            msg.includes('network') ||
            msg.includes('load failed') ||
            error.name === 'AuthRetryableFetchError' ||
            error.status === 0
          ) {
            console.warn('Supabase registration network unreachable. Activating local offline account.');
            return createLocalSession(email, name, phone);
          }
          throw new Error(error.message || 'Supabase registration failed.');
        }

        if (data?.user) {
          // If Supabase has email confirmation enabled, session is null until user confirms link
          if (!data.session) {
            return {
              emailConfirmationRequired: true,
              email: data.user.email,
              user: data.user
            };
          }
          const profile = await buildProfileFromSupabase(data.user);
          setUser(profile);
          return profile;
        }
      } catch (err) {
        // If Supabase server is unreachable, activate local offline account
        if (
          err.name === 'TypeError' ||
          err.name === 'AuthRetryableFetchError' ||
          err.message?.toLowerCase().includes('failed to fetch') ||
          err.message?.toLowerCase().includes('network') ||
          err.message?.toLowerCase().includes('load failed')
        ) {
          console.warn('Supabase auth server unreachable. Activating local offline account.');
          return createLocalSession(email, name, phone);
        }
        throw err;
      }
    } else {
      return createLocalSession(email, name, phone);
    }
  };

  // Password reset handler
  const resetPassword = async (email) => {
    if (!email?.trim()) throw new Error('Please enter your email address.');
    if (isSupabaseConfigured && supabase) {
      try {
        const { error } = await supabase.auth.resetPasswordForEmail(email.trim().toLowerCase(), {
          redirectTo: `${window.location.origin}/login`
        });
        if (error) {
          const msg = (error.message || '').toLowerCase();
          if (
            msg.includes('failed to fetch') ||
            msg.includes('network') ||
            error.name === 'AuthRetryableFetchError'
          ) {
            console.warn('Supabase unreachable; password reset simulated locally.');
            return true;
          }
          throw new Error(error.message);
        }
        return true;
      } catch (err) {
        if (
          err.name === 'TypeError' ||
          err.name === 'AuthRetryableFetchError' ||
          err.message?.toLowerCase().includes('failed to fetch') ||
          err.message?.toLowerCase().includes('network')
        ) {
          console.warn('Supabase unreachable; password reset simulated locally.');
          return true;
        }
        throw err;
      }
    }
    return true;
  };

  // Logout handler
  const logout = async () => {
    if (isSupabaseConfigured && supabase) {
      try {
        await supabase.auth.signOut();
      } catch (err) {
        console.warn('Error signing out from Supabase:', err);
      }
    }
    localStorage.removeItem(STORAGE_KEY);
    setUser(null);
  };

  // Update profile
  const updateProfile = async (updates) => {
    if (isSupabaseConfigured && supabase && user?.id) {
      try {
        const payload = {};
        if (updates.name !== undefined) payload.name = updates.name;
        if (updates.phone !== undefined) payload.phone = updates.phone;
        if (updates.defaultPreference !== undefined) payload.default_preference = updates.defaultPreference;
        payload.updated_at = new Date().toISOString();

        const { error } = await supabase
          .from('profiles')
          .update(payload)
          .eq('id', user.id);

        if (error) console.warn('Supabase profile update warning:', error);
      } catch (err) {
        console.warn('Failed to update Supabase profile:', err);
      }
    }

    setUser((prev) => {
      const updated = { ...prev, ...updates };
      if (!isSupabaseConfigured) {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
      }
      return updated;
    });
  };

  const value = {
    user,
    isAuthenticated: !!user,
    isSupabase: isSupabaseConfigured,
    loading,
    login,
    loginDemo,
    signup,
    logout,
    resetPassword,
    updateProfile
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
