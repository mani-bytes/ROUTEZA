import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { supabase, isSupabaseConfigured } from '../services/supabase';
import { useAuth } from './AuthContext';

const SavedJourneysContext = createContext(null);

const STORAGE_KEY = 'routeza_saved_journeys';

const DEFAULT_SAVED = [
  {
    id: 'save_1',
    from: 'Vadipatti (TP)',
    to: 'Poolampatti',
    preference: 'Fastest',
    title: 'Daily Rural Corridor',
    savedAt: 'Today, 08:30 AM'
  },
  {
    id: 'save_2',
    from: 'Madurai',
    to: 'Usilampatti',
    preference: 'Fastest',
    title: 'West District Transit',
    savedAt: 'Yesterday'
  }
];

export function SavedJourneysProvider({ children }) {
  const { user, isAuthenticated } = useAuth();
  const [savedJourneys, setSavedJourneys] = useState([]);
  const [isLoading, setIsLoading] = useState(false);

  // Format relative or date string for display
  const formatDateLabel = (isoDate) => {
    if (!isoDate) return 'Just now';
    try {
      const d = new Date(isoDate);
      return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
    } catch {
      return 'Recently';
    }
  };

  // Fetch from Supabase when user logs in or switches
  const loadSupabaseJourneys = useCallback(async () => {
    if (!isSupabaseConfigured || !supabase || !user?.id) return;
    setIsLoading(true);

    try {
      const { data, error } = await supabase
        .from('saved_journeys')
        .select('*')
        .eq('user_id', user.id)
        .order('saved_at', { ascending: false });

      if (error) {
        console.warn('Failed to load journeys from Supabase:', error);
        return;
      }

      if (data) {
        const mapped = data.map((item) => ({
          id: item.id,
          from: item.from_location,
          to: item.to_location,
          preference: item.preference || 'Fastest',
          title: item.title || `${item.from_location} → ${item.to_location}`,
          savedAt: formatDateLabel(item.saved_at),
          rawSavedAt: item.saved_at
        }));
        setSavedJourneys(mapped);
      }
    } catch (err) {
      console.warn('Error fetching Supabase journeys:', err);
    } finally {
      setIsLoading(false);
    }
  }, [user?.id]);

  useEffect(() => {
    if (isSupabaseConfigured && isAuthenticated && user?.id) {
      loadSupabaseJourneys();
    } else {
      // Local fallback
      try {
        const stored = localStorage.getItem(STORAGE_KEY);
        if (stored) {
          setSavedJourneys(JSON.parse(stored));
        } else {
          setSavedJourneys(DEFAULT_SAVED);
          localStorage.setItem(STORAGE_KEY, JSON.stringify(DEFAULT_SAVED));
        }
      } catch (err) {
        console.warn('Failed to parse saved journeys:', err);
        setSavedJourneys(DEFAULT_SAVED);
      }
    }
  }, [isAuthenticated, user?.id, loadSupabaseJourneys]);

  const saveJourney = async (from, to, preference = 'Fastest', title = '') => {
    if (!from || !to) return;

    // Prevent duplicates
    const alreadyExists = savedJourneys.some(
      (j) => j.from.toLowerCase() === from.toLowerCase() && j.to.toLowerCase() === to.toLowerCase()
    );
    if (alreadyExists) return;

    const journeyTitle = title || `${from} → ${to}`;

    if (isSupabaseConfigured && supabase && user?.id) {
      try {
        const { data, error } = await supabase
          .from('saved_journeys')
          .insert({
            user_id: user.id,
            from_location: from,
            to_location: to,
            preference: preference || 'Fastest',
            title: journeyTitle,
          })
          .select()
          .single();

        if (!error && data) {
          const newEntry = {
            id: data.id,
            from: data.from_location,
            to: data.to_location,
            preference: data.preference,
            title: data.title,
            savedAt: 'Just now',
            rawSavedAt: data.saved_at
          };
          setSavedJourneys((prev) => [newEntry, ...prev]);
          return;
        }
      } catch (err) {
        console.warn('Failed to persist saved journey to Supabase:', err);
      }
    }

    // Local state fallback
    const newJourney = {
      id: `save_${Date.now()}`,
      from,
      to,
      preference,
      title: journeyTitle,
      savedAt: 'Just now'
    };

    setSavedJourneys((prev) => {
      const updated = [newJourney, ...prev];
      localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
      return updated;
    });
  };

  const removeJourney = async (id) => {
    if (isSupabaseConfigured && supabase && user?.id) {
      try {
        await supabase
          .from('saved_journeys')
          .delete()
          .eq('id', id)
          .eq('user_id', user.id);
      } catch (err) {
        console.warn('Failed to delete journey from Supabase:', err);
      }
    }

    setSavedJourneys((prev) => {
      const updated = prev.filter((j) => j.id !== id);
      if (!isSupabaseConfigured) {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
      }
      return updated;
    });
  };

  const isSaved = (from, to) => {
    if (!from || !to) return false;
    return savedJourneys.some(
      (j) => j.from.toLowerCase() === from.toLowerCase() && j.to.toLowerCase() === to.toLowerCase()
    );
  };

  const value = {
    savedJourneys,
    saveJourney,
    removeJourney,
    isSaved,
    isLoadingJourneys: isLoading,
    refreshJourneys: loadSupabaseJourneys
  };

  return (
    <SavedJourneysContext.Provider value={value}>
      {children}
    </SavedJourneysContext.Provider>
  );
}

export function useSavedJourneys() {
  const context = useContext(SavedJourneysContext);
  if (!context) {
    throw new Error('useSavedJourneys must be used within SavedJourneysProvider');
  }
  return context;
}
