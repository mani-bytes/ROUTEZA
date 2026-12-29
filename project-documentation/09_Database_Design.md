# ROUTEZA — Comprehensive Database Design & Schema Architecture

**Document Identifier:** `ROUTEZA-DOC-09`  
**System Title:** Machine Learning-Based Reliability-Aware Multi-Criteria Route Recommendation System for Public Transportation in Rural and Semi-Urban Tamil Nadu  
**Target District:** Madurai District, Tamil Nadu, India  
**Schema Source:** `supabase_schema.sql` and `backend/app/services/supabase_service.py`  

---

## 1. Storage Architecture Overview

ROUTEZA implements a hybrid, resilient storage architecture:
1. **Cloud Relational Persistence:** Cloud-hosted PostgreSQL managed through Supabase, providing declarative Row Level Security (RLS), ACID compliance, foreign key constraints, automated user creation triggers, and indexed telemetry.
2. **Offline Client-Side Mirror:** Browser-based `localStorage` managed via React Context (`AuthContext.jsx` and `SavedJourneysContext.jsx`), guaranteeing that users can bookmark routes and test the application even when disconnected from the cloud.

---

## 2. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    AUTH_USERS ||--|| PROFILES : "has profile (1:1)"
    AUTH_USERS ||--o{ SAVED_JOURNEYS : "saves (1:N)"
    AUTH_USERS ||--o{ ROUTE_HISTORY : "queries (1:N)"

    AUTH_USERS {
        uuid id PK
        string email
        string encrypted_password
        timestamp created_at
    }

    PROFILES {
        uuid id PK,FK "References auth.users(id)"
        text email "User email address"
        text name "Full display name"
        text phone "Contact phone number"
        text default_preference "Fastest, Cheapest, etc."
        timestamp created_at "Account creation UTC"
        timestamp updated_at "Profile last modified UTC"
    }

    SAVED_JOURNEYS {
        uuid id PK "gen_random_uuid()"
        uuid user_id FK "References auth.users(id)"
        text from_location "Origin Census settlement"
        text to_location "Destination Census settlement"
        text preference "Routing preference mode"
        text title "User-defined route label"
        timestamp saved_at "Timestamp of bookmark"
    }

    ROUTE_HISTORY {
        uuid id PK "gen_random_uuid()"
        uuid user_id FK "Optional references auth.users(id)"
        text from_location "Searched origin"
        text to_location "Searched destination"
        text preference "Requested preference"
        timestamp queried_at "Timestamp of search"
    }
```

---

## 3. Database Tables & Field Definitions

### 3.1 Table: `public.profiles`
- **Purpose:** Stores extended user profile information linked directly to Supabase authentication identity.
- **Primary Key:** `id` (UUID, Foreign Key referencing `auth.users(id)` ON DELETE CASCADE).
- **Row Level Security (RLS):** Enabled. Users can only select, insert, or update their own profile row (`auth.uid() = id`).

| Field Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY`, `REFERENCES auth.users(id) ON DELETE CASCADE` | Matches authentication user ID |
| `email` | `TEXT` | `NOT NULL` | Commuter's registered email |
| `name` | `TEXT` | Nullable | Full name of traveler |
| `phone` | `TEXT` | Nullable | Optional contact phone |
| `default_preference` | `TEXT` | `DEFAULT 'Fastest'` | User's preferred routing mode |
| `created_at` | `TIMESTAMPTZ`| `DEFAULT TIMEZONE('utc', NOW()) NOT NULL` | Creation timestamp |
| `updated_at` | `TIMESTAMPTZ`| `DEFAULT TIMEZONE('utc', NOW()) NOT NULL` | Last update timestamp |

---

### 3.2 Table: `public.saved_journeys`
- **Purpose:** Stores recurring or favorited transit trips saved by commuters.
- **Primary Key:** `id` (`UUID`, generated via `gen_random_uuid()`).
- **Foreign Key:** `user_id` (`UUID`, referencing `auth.users(id)` ON DELETE CASCADE).
- **Row Level Security (RLS):** Enabled. Commuters can only view, insert, update, or delete their own saved trips (`auth.uid() = user_id`).

| Field Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY`, `DEFAULT gen_random_uuid()` | Unique record identifier |
| `user_id` | `UUID` | `NOT NULL`, `REFERENCES auth.users(id)` | Owner user account |
| `from_location` | `TEXT` | `NOT NULL` | Origin Census village or town |
| `to_location` | `TEXT` | `NOT NULL` | Destination Census village or town |
| `preference` | `TEXT` | `DEFAULT 'Fastest'` | Preferred routing mode |
| `title` | `TEXT` | Nullable | Optional custom trip title (e.g. "College Daily") |
| `saved_at` | `TIMESTAMPTZ`| `DEFAULT TIMEZONE('utc', NOW()) NOT NULL` | Timestamp trip was saved |

**Performance Indices:**
- `idx_saved_journeys_user_id`: B-tree index on `user_id` for fast user filtering.
- `idx_saved_journeys_saved_at`: B-tree index on `saved_at DESC` for chronological ordering.

---

### 3.3 Table: `public.route_history`
- **Purpose:** Logs route queries to provide search telemetry and identify high-demand transit corridors across rural Madurai.
- **Primary Key:** `id` (`UUID`, generated via `gen_random_uuid()`).
- **Foreign Key:** `user_id` (`UUID`, optional reference to `auth.users(id)` ON DELETE CASCADE; nullable for anonymous queries).
- **Row Level Security (RLS):** Enabled. Any commuter can insert queries (`WITH CHECK (true)`), but authenticated users can only view their own history (`auth.uid() = user_id`).

| Field Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY`, `DEFAULT gen_random_uuid()` | Unique telemetry identifier |
| `user_id` | `UUID` | Nullable, `REFERENCES auth.users(id)` | User ID if authenticated |
| `from_location` | `TEXT` | `NOT NULL` | Searched origin |
| `to_location` | `TEXT` | `NOT NULL` | Searched destination |
| `preference` | `TEXT` | `DEFAULT 'Fastest'` | Preference requested |
| `queried_at` | `TIMESTAMPTZ`| `DEFAULT TIMEZONE('utc', NOW()) NOT NULL` | Query timestamp |

**Performance Indices:**
- `idx_route_history_user_id`: B-tree index on `user_id`.
- `idx_route_history_queried_at`: B-tree index on `queried_at DESC`.

---

## 4. Database Triggers & Stored Procedures

### Automatic Profile Creation Trigger (`handle_new_user`)
When a new commuter registers through Supabase Auth (via email/password or OAuth), PostgreSQL automatically creates a corresponding row in `public.profiles`:

```sql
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

CREATE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW EXECUTE PROCEDURE public.handle_new_user();
```

---

## 5. Security & Row Level Security (RLS) Analysis

1. **Principle of Least Privilege:** RLS guarantees that no user can read, modify, or delete another commuter's saved journeys or personal profiles. All queries are scoped to `auth.uid() = user_id` at the database engine level.
2. **Service Role Security Bypass:** The backend API server utilizes the Supabase `SERVICE_ROLE_KEY` exclusively for administrative tasks (such as logging server-side telemetry in `route_history`), while client-side React code uses the restricted `ANON_KEY`.
3. **Cascade Deletion Integrity:** Foreign keys use `ON DELETE CASCADE`, ensuring that if a user deletes their account, all associated profiles, saved journeys, and query history are purged automatically without leaving orphaned records.

