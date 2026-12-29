-- ==============================================================================
-- ROUTEZA / MADURAI TRANSIT - SUPABASE DATABASE SCHEMA & RLS POLICIES
-- ==============================================================================
-- Run this script in the Supabase SQL Editor:
-- 1. Open your Supabase Dashboard: https://supabase.com/dashboard
-- 2. Select your Project -> Click on "SQL Editor" on the left menu
-- 3. Click "+ New query", paste this file's contents, and click "Run"
-- ==============================================================================

-- 1. Ensure required extensions
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ==============================================================================
-- 2. PROFILES TABLE (Linked 1-to-1 with Supabase Auth users)
-- ==============================================================================
CREATE TABLE IF NOT EXISTS public.profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    email TEXT NOT NULL,
    name TEXT,
    phone TEXT,
    default_preference TEXT DEFAULT 'Fastest',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT TIMEZONE('utc'::text, NOW()) NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT TIMEZONE('utc'::text, NOW()) NOT NULL
);

-- Enable Row Level Security (RLS)
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;

-- Profiles RLS Policies
DROP POLICY IF EXISTS "Users can view own profile" ON public.profiles;
CREATE POLICY "Users can view own profile"
    ON public.profiles
    FOR SELECT
    USING (auth.uid() = id);

DROP POLICY IF EXISTS "Users can insert own profile" ON public.profiles;
CREATE POLICY "Users can insert own profile"
    ON public.profiles
    FOR INSERT
    WITH CHECK (auth.uid() = id);

DROP POLICY IF EXISTS "Users can update own profile" ON public.profiles;
CREATE POLICY "Users can update own profile"
    ON public.profiles
    FOR UPDATE
    USING (auth.uid() = id)
    WITH CHECK (auth.uid() = id);

-- ==============================================================================
-- 3. AUTOMATIC PROFILE CREATION TRIGGER
-- When a user signs up via Supabase Auth, automatically create their profile row
-- ==============================================================================
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO public.profiles (id, email, name, phone, default_preference)
    VALUES (
        NEW.id,
        NEW.email,
        COALESCE(NEW.raw_user_meta_data->>'name', INITCAP(SPLIT_PART(NEW.email, '@', 1))),
        COALESCE(NEW.raw_user_meta_data->>'phone', ''),
        COALESCE(NEW.raw_user_meta_data->>'default_preference', 'Fastest')
    )
    ON CONFLICT (id) DO UPDATE SET
        email = EXCLUDED.email,
        name = COALESCE(EXCLUDED.name, public.profiles.name),
        updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW EXECUTE PROCEDURE public.handle_new_user();

-- ==============================================================================
-- 4. SAVED JOURNEYS TABLE
-- Stores user's favorited or recurring transit trips
-- ==============================================================================
CREATE TABLE IF NOT EXISTS public.saved_journeys (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    from_location TEXT NOT NULL,
    to_location TEXT NOT NULL,
    preference TEXT DEFAULT 'Fastest',
    title TEXT,
    saved_at TIMESTAMP WITH TIME ZONE DEFAULT TIMEZONE('utc'::text, NOW()) NOT NULL
);

-- Index for speedy retrieval per user
CREATE INDEX IF NOT EXISTS idx_saved_journeys_user_id ON public.saved_journeys(user_id);
CREATE INDEX IF NOT EXISTS idx_saved_journeys_saved_at ON public.saved_journeys(saved_at DESC);

-- Enable RLS
ALTER TABLE public.saved_journeys ENABLE ROW LEVEL SECURITY;

-- Saved Journeys RLS Policies
DROP POLICY IF EXISTS "Users can view own saved journeys" ON public.saved_journeys;
CREATE POLICY "Users can view own saved journeys"
    ON public.saved_journeys
    FOR SELECT
    USING (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users can insert own saved journeys" ON public.saved_journeys;
CREATE POLICY "Users can insert own saved journeys"
    ON public.saved_journeys
    FOR INSERT
    WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users can update own saved journeys" ON public.saved_journeys;
CREATE POLICY "Users can update own saved journeys"
    ON public.saved_journeys
    FOR UPDATE
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users can delete own saved journeys" ON public.saved_journeys;
CREATE POLICY "Users can delete own saved journeys"
    ON public.saved_journeys
    FOR DELETE
    USING (auth.uid() = user_id);

-- ==============================================================================
-- 5. ROUTE SEARCH HISTORY & TRANSIT LOGS
-- ==============================================================================
CREATE TABLE IF NOT EXISTS public.route_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
    from_location TEXT NOT NULL,
    to_location TEXT NOT NULL,
    preference TEXT DEFAULT 'Fastest',
    queried_at TIMESTAMP WITH TIME ZONE DEFAULT TIMEZONE('utc'::text, NOW()) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_route_history_user_id ON public.route_history(user_id);
CREATE INDEX IF NOT EXISTS idx_route_history_queried_at ON public.route_history(queried_at DESC);

-- Enable RLS
ALTER TABLE public.route_history ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Users can view own route history" ON public.route_history;
CREATE POLICY "Users can view own route history"
    ON public.route_history
    FOR SELECT
    USING (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users can insert own route history" ON public.route_history;
CREATE POLICY "Users can insert own route history"
    ON public.route_history
    FOR INSERT
    WITH CHECK (true);

-- ==============================================================================
-- 6. SERVICE ROLE PERMISSIONS (For Backend API Server access)
-- The Supabase Service Role key automatically bypasses RLS when needed by FastAPI.
-- ==============================================================================
