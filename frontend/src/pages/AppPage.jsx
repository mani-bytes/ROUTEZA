import React, { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import {
  ArrowLeftRight,
  Clock,
  Calendar,
  Layers,
  ArrowRight,
  Bookmark,
  BookmarkCheck,
  ChevronDown,
  ChevronUp,
  Sparkles,
  MapPin,
  CheckCircle2,
  Navigation,
  Compass,
  AlertTriangle,
  Info,
  Map,
  ShieldCheck,
  RotateCcw,
  Camera,
  MessageSquarePlus,
  Users
} from 'lucide-react';
import { recommendRoute, logSearchHistory } from '../services/api';
import { useSavedJourneys } from '../context/SavedJourneysContext';
import { useAuth } from '../context/AuthContext';
import LocationAutocomplete from '../components/LocationAutocomplete';
import RoutezaTimeline from '../components/RoutezaTimeline';
import RoutezaMap from '../components/RoutezaMap';
import TripFeedbackModal from '../components/TripFeedbackModal';

export default function AppPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { user } = useAuth();
  const [fromLoc, setFromLoc] = useState(searchParams.get('from') || 'Vadipatti (TP)');
  const [toLoc, setToLoc] = useState(searchParams.get('to') || 'Poolampatti');
  const [date, setDate] = useState('2026-10-10');
  const [time, setTime] = useState(searchParams.get('time') || '08:00');
  const [preference, setPreference] = useState(searchParams.get('preference') || 'Fastest');

  const [recommendation, setRecommendation] = useState(null);
  const [activeRouteIndex, setActiveRouteIndex] = useState(0);
  const [showTimeline, setShowTimeline] = useState(true);
  const [showDiagnostics, setShowDiagnostics] = useState(false);
  const [feedbackModalOpen, setFeedbackModalOpen] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  const { saveJourney, removeJourney, isSaved } = useSavedJourneys();

  const preferencesList = [
    { id: 'Fastest', label: 'Fastest', icon: '⏱' },
    { id: 'Cheapest', label: 'Cheapest', icon: '₹' },
    { id: 'Least Waiting', label: 'Least Waiting', icon: '⌛' },
    { id: 'Fewest Transfers', label: 'Fewest Transfers', icon: '⇄' },
    { id: 'Most Reliable', label: 'Most Reliable', icon: '🛡' },
    { id: 'Balanced', label: 'Balanced', icon: '⚖' }
  ];

  // Load initial journey smoothly (and react when chatbot loads a route via URL params)
  useEffect(() => {
    const qFrom = searchParams.get('from') || 'Vadipatti (TP)';
    const qTo = searchParams.get('to') || 'Poolampatti';
    const qTime = searchParams.get('time') || '08:00';
    const qPref = searchParams.get('preference') || 'Fastest';
    setFromLoc(qFrom);
    setToLoc(qTo);
    setTime(qTime);
    setPreference(qPref);
    handleSearch(qFrom, qTo, '2026-10-10', qTime, qPref);
  }, [searchParams]);

  const handleSwap = () => {
    const temp = fromLoc;
    setFromLoc(toLoc);
    setToLoc(temp);
  };

  const handleSearch = async (
    from = fromLoc,
    to = toLoc,
    d = date,
    t = time,
    pref = preference
  ) => {
    if (!from || !to) {
      setError('Please select both a starting location and a destination.');
      return;
    }
    if (from.trim().toLowerCase() === to.trim().toLowerCase()) {
      setError('Starting location and destination cannot be the same place.');
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const data = await recommendRoute({
        from: from.trim(),
        to: to.trim(),
        date: d,
        time: t,
        preference: pref
      });
      setRecommendation(data);
      setActiveRouteIndex(0);
      setShowTimeline(true);
      logSearchHistory({
        from: from.trim(),
        to: to.trim(),
        preference: pref,
        userId: user?.id,
      });
    } catch (err) {
      setError(err.message || 'Unable to calculate route. Please try another pair of locations.');
      setRecommendation(null);
    } finally {
      setIsLoading(false);
    }
  };

  const formatHoursMinutes = (minutes) => {
    if (!minutes && minutes !== 0) return 'Not available';
    const total = Math.round(minutes);
    const hrs = Math.floor(total / 60);
    const mins = total % 60;
    if (hrs === 0) return `${mins}m`;
    return `${hrs}h ${mins}m`;
  };

  /**
   * Provides clean, realistic bus fares based on verified tabular data
   * or standard Tamil Nadu State Transport Corporation (TNSTC) distance tariffs.
   */
  const getCleanPrice = (r) => {
    if (!r) return { amount: '₹20', label: 'Est. Bus Fare', isEstimated: true, isCommunity: false };
    if (r.fare != null && !isNaN(r.fare) && Number(r.fare) > 0) {
      if (r.fare_source === 'COMMUNITY_VERIFIED' && (r.feedback_count || 0) > 0) {
        return {
          amount: `₹${Math.round(r.fare)}`,
          label: `Community Fare (n=${r.feedback_count})`,
          isEstimated: false,
          isCommunity: true,
        };
      }
      return {
        amount: `₹${Math.round(r.fare)}`,
        label: 'Verified Fare',
        isEstimated: false,
        isCommunity: false,
      };
    }
    // TNSTC Government Bus tariff formula:
    // Base stage fare: ₹7 + distance-based rate (~₹0.85/km ordinary to ₹1.05/km express)
    const dist = r.in_vehicle_distance_km || (r.travel_time_min ? (r.travel_time_min * 0.72) : 25);
    const estFare = Math.max(10, Math.round(7 + dist * 0.90));
    return {
      amount: `₹${estFare}`,
      label: 'Est. TNSTC Fare',
      isEstimated: true,
      isCommunity: false,
    };
  };

  const routes = recommendation?.routes || [];
  const activeRoute = routes[activeRouteIndex] || routes[0] || null;

  // Determine Level and Status
  const isGeoEstimate =
    recommendation?.source === 'GEOGRAPHIC_ESTIMATE' ||
    recommendation?.level?.includes('GEOGRAPHIC') ||
    activeRoute?.source === 'GEOGRAPHIC_ESTIMATE' ||
    activeRoute?.validation_status === 'GEOGRAPHIC_ROAD_ESTIMATE';

  const isAiRoute =
    !isGeoEstimate &&
    (recommendation?.source === 'AI_CALCULATED' ||
     recommendation?.source === 'AI_ASSISTED' ||
     recommendation?.level?.includes('AI-ASSISTED') ||
     activeRoute?.source === 'AI_CALCULATED' ||
     activeRoute?.source === 'AI_ASSISTED' ||
     (activeRoute?.status && activeRoute.status.startsWith('AI_')));

  const isVerifiedRoute = !isGeoEstimate && !isAiRoute;

  const isCurrentSaved = activeRoute ? isSaved(recommendation?.from, recommendation?.to) : false;

  const handleBookmarkToggle = () => {
    if (!recommendation) return;
    if (isCurrentSaved) {
      removeJourney(recommendation.from, recommendation.to);
    } else {
      saveJourney(recommendation.from, recommendation.to, preference);
    }
  };

  const isFallbackScoring = recommendation?.scoring_mode && recommendation.scoring_mode.includes('fallback');

  return (
    <div className="routeza-app-page">
      <div className="content-container">
        {/* Startup Hero Header */}
        <div className="planner-hero-intro text-center">
          <h1 className="planner-main-heading">Where are you going?</h1>
          <p className="planner-main-subheading">Discover transit journeys across Madurai district.</p>
        </div>

        {/* Minimalist Journey Planner Card */}
        <div className="routeza-planner-card">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSearch();
            }}
          >
            {/* Origin & Destination with Swap */}
            <div className="planner-od-grid">
              <div className="od-input-cell">
                <LocationAutocomplete
                  id="from-loc-input"
                  label="From"
                  value={fromLoc}
                  onChange={setFromLoc}
                  placeholder="Search starting location"
                  icon={MapPin}
                  iconColor="var(--color-secondary-teal)"
                  required={true}
                />
              </div>

              <div className="od-swap-cell">
                <button
                  type="button"
                  className="btn-od-swap"
                  onClick={handleSwap}
                  title="Swap locations"
                  aria-label="Swap starting location and destination"
                >
                  <ArrowLeftRight size={15} />
                </button>
              </div>

              <div className="od-input-cell">
                <LocationAutocomplete
                  id="to-loc-input"
                  label="To"
                  value={toLoc}
                  onChange={setToLoc}
                  placeholder="Search destination"
                  icon={MapPin}
                  iconColor="var(--color-coral)"
                  required={true}
                />
              </div>
            </div>

            {/* Parameters Row */}
            <div className="planner-params-row">
              <div className="param-field">
                <label className="param-label" htmlFor="param-date">
                  <Calendar size={13} />
                  <span>Date</span>
                </label>
                <input
                  id="param-date"
                  type="date"
                  className="param-input"
                  value={date}
                  onChange={(e) => setDate(e.target.value)}
                  required
                />
              </div>

              <div className="param-field">
                <label className="param-label" htmlFor="param-time">
                  <Clock size={13} />
                  <span>Time</span>
                </label>
                <input
                  id="param-time"
                  type="time"
                  className="param-input"
                  value={time}
                  onChange={(e) => setTime(e.target.value)}
                  required
                />
              </div>

              <div className="param-field param-preference-field">
                <label className="param-label">
                  <Layers size={13} />
                  <span>Preference</span>
                </label>
                <div className="preference-pills-wrap">
                  {preferencesList.map((item) => {
                    const isSelected = preference === item.id;
                    return (
                      <button
                        key={item.id}
                        type="button"
                        className={`pref-pill-btn ${isSelected ? 'pref-selected' : ''}`}
                        onClick={() => {
                          setPreference(item.id);
                          if (fromLoc && toLoc) {
                            handleSearch(fromLoc, toLoc, date, time, item.id);
                          }
                        }}
                      >
                        <span className="pref-icon">{item.icon}</span>
                        <span className="pref-text">{item.label}</span>
                      </button>
                    );
                  })}
                </div>
              </div>

              <div className="param-submit-cell">
                <button
                  type="submit"
                  className="btn-find-routes"
                  disabled={isLoading || !fromLoc || !toLoc}
                >
                  {isLoading ? (
                    <>
                      <div className="routeza-spinner-sm" />
                      <span>Finding...</span>
                    </>
                  ) : (
                    <>
                      <span>Find Routes</span>
                      <ArrowRight size={15} />
                    </>
                  )}
                </button>
              </div>
            </div>
          </form>
        </div>

        {/* Error Notice */}
        {error && (
          <div className="routeza-notice-banner notice-error" style={{ marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '0.75rem', padding: '1rem', background: '#FEF2F2', border: '1px solid #FECACA', borderRadius: 'var(--radius-sm)' }}>
            <AlertTriangle size={18} color="#DC2626" />
            <span style={{ fontSize: '13px', color: '#991B1B', fontWeight: '500' }}>{error}</span>
          </div>
        )}

        {/* Route Results Area */}
        {recommendation && activeRoute && (
          <div className="routeza-results-container">
            <div className="results-section-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '1rem' }}>
              <div>
                <span className="section-eyebrow" style={{ fontSize: '11px', fontWeight: '700', textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-secondary-teal)' }}>
                  Recommended Journey Options
                </span>
                <h2 className="results-headline" style={{ fontSize: '1.5rem', fontWeight: '800', color: 'var(--color-primary-teal)', margin: '2px 0 0' }}>
                  {recommendation.from} → {recommendation.to}
                </h2>
              </div>

              {/* Preference fallback notice pill */}
              {isFallbackScoring && (
                <div style={{ display: 'inline-flex', alignItems: 'center', gap: '5px', fontSize: '11px', background: '#FEF3C7', color: '#92400E', padding: '4px 10px', borderRadius: 'var(--radius-pill)', border: '1px solid #FDE68A' }}>
                  <Info size={12} />
                  <span>{recommendation.scoring_mode}</span>
                </div>
              )}
            </div>

            {/* Recommended Hero Card */}
            <div className="routeza-hero-card" style={{ background: '#FFFFFF', border: '1px solid var(--color-border)', borderRadius: 'var(--radius-lg)', boxShadow: 'var(--shadow-card)', overflow: 'hidden', marginBottom: '2rem' }}>
              <div className="hero-card-top-bar" style={{ padding: '1rem 1.5rem', borderBottom: '1px solid var(--color-border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: '#FAFCFB' }}>
                <div className="hero-badge-group" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
                  <span className="hero-tag-brand" style={{ background: 'var(--color-primary-teal)', color: '#FFFFFF', padding: '3px 9px', borderRadius: 'var(--radius-pill)', fontSize: '11px', fontWeight: '700' }}>
                    Rank #{activeRoute.rank || 1} • {activeRoute.title || 'Recommended'}
                  </span>

                  {/* Explicit Data Verification Status Badges */}
                  {isVerifiedRoute && (
                    <span style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', background: '#ECFDF5', color: '#065F46', border: '1px solid #A7F3D0', padding: '2px 8px', borderRadius: 'var(--radius-pill)', fontSize: '11px', fontWeight: '700' }}>
                      <CheckCircle2 size={12} />
                      <span>Verified Transit Route</span>
                    </span>
                  )}

                  {isAiRoute && (
                    <span style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', background: '#E0F2FE', color: '#0369A1', border: '1px solid #BAE6FD', padding: '2px 8px', borderRadius: 'var(--radius-pill)', fontSize: '11px', fontWeight: '700' }} title="Intermediate connections validated; bus timetable unverified">
                      <Sparkles size={12} />
                      <span>AI-Assisted Candidate</span>
                    </span>
                  )}

                  {isGeoEstimate && (
                    <span style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', background: '#FEF3C7', color: '#92400E', border: '1px solid #FDE68A', padding: '2px 8px', borderRadius: 'var(--radius-pill)', fontSize: '11px', fontWeight: '700' }} title="Road corridor estimate; not a confirmed bus route">
                      <Compass size={12} />
                      <span>Geographic Estimate</span>
                    </span>
                  )}

                  {/* Route Reliability Badge */}
                  {activeRoute.reliability_score != null && (
                    <span
                      style={{
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: '4px',
                        background: '#EFF6FF',
                        color: '#1D4ED8',
                        border: '1px solid #BFDBFE',
                        padding: '2px 8px',
                        borderRadius: 'var(--radius-pill)',
                        fontSize: '11px',
                        fontWeight: '700',
                      }}
                      title={
                        `${activeRoute.reliability_explanation || `Reliability score: ${Math.round(activeRoute.reliability_score * 100)}%`}` +
                        (activeRoute.reliability_model_mode === 'SELF_LEARNING_RECALIBRATED'
                          ? ' [Self-Learning Model Active]'
                          : ' [Prior-Calibrated Model]')
                      }
                    >
                      <ShieldCheck size={12} />
                      <span>
                        {activeRoute.reliability_rating || `${Math.round(activeRoute.reliability_score * 100)}% Reliable`}
                        {activeRoute.reliability_model_mode === 'SELF_LEARNING_RECALIBRATED' ? ' · Live' : ''}
                      </span>
                    </span>
                  )}

                  {/* Community Verified Feedback Badge */}
                  {(activeRoute.feedback_count || 0) > 0 && (
                    <span
                      className="hero-tag-community"
                      title={`Backed by ${activeRoute.feedback_count} real commuter trip report(s)`}
                    >
                      <Users size={12} />
                      <span>
                        Community Verified (n={activeRoute.feedback_count})
                      </span>
                    </span>
                  )}
                </div>

                <div className="hero-actions-cluster" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
                  <button
                    type="button"
                    className="btn-report-trip"
                    onClick={() => setFeedbackModalOpen(true)}
                    title="Submit actual fare, waiting time, and delay to improve corridor accuracy"
                  >
                    <MessageSquarePlus size={13} />
                    <span>Report Trip</span>
                  </button>

                  <button
                    type="button"
                    onClick={() => {
                      navigate('/signboard', {
                        state: {
                          origin: recommendation.from,
                          destination: recommendation.to,
                          routePath: activeRoute.path,
                        },
                      });
                    }}
                    style={{
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: '5px',
                      background: '#F0FDF4',
                      color: 'var(--color-primary-teal)',
                      border: '1px solid #BBF7D0',
                      borderRadius: 'var(--radius-pill)',
                      padding: '4px 10px',
                      fontSize: '11.5px',
                      fontWeight: '700',
                      cursor: 'pointer',
                      transition: 'all 0.15s ease',
                    }}
                    title="Scan an approaching bus destination board to check if it matches your destination"
                  >
                    <Camera size={13} color="var(--color-secondary-teal)" />
                    <span>Verify Bus Board</span>
                  </button>

                  <button
                    type="button"
                    className={`btn-bookmark-action ${isCurrentSaved ? 'bookmarked' : ''}`}
                    onClick={handleBookmarkToggle}
                    title={isCurrentSaved ? 'Journey saved' : 'Save this journey'}
                  >
                    {isCurrentSaved ? <BookmarkCheck size={16} /> : <Bookmark size={16} />}
                    <span>{isCurrentSaved ? 'Saved' : 'Save'}</span>
                  </button>
                </div>
              </div>

              {/* Comprehensive Metric Strip with Verified vs Estimated Indicators */}
              <div className="hero-metrics-strip">
                {/* 1. Travel Time */}
                <div className="hero-metric-cell">
                  <span className="metric-large-number">
                    {formatHoursMinutes(activeRoute.travel_time_min)}
                  </span>
                  <span className="metric-small-label">
                    {activeRoute.metrics_status?.travel_time === 'verified' ? 'Verified Time' : 'Estimated Time'}
                  </span>
                </div>

                <div className="metric-divider" />

                {/* 2. Transfers */}
                <div className="hero-metric-cell">
                  <span className="metric-large-number">
                    {activeRoute.transfers === 0 ? 'Direct' : `${activeRoute.transfers} transfer${activeRoute.transfers > 1 ? 's' : ''}`}
                  </span>
                  <span className="metric-small-label">Transfers</span>
                </div>

                <div className="metric-divider" />

                {/* 3. Fare / Clean Price */}
                <div className="hero-metric-cell">
                  <span className="metric-large-number" style={{ color: 'var(--color-primary-teal)' }}>
                    {getCleanPrice(activeRoute).amount}
                  </span>
                  <span className="metric-small-label" title={getCleanPrice(activeRoute).isEstimated ? 'Estimated using TNSTC government distance fare slabs' : 'Verified Transit Tariff'}>
                    {getCleanPrice(activeRoute).label}
                  </span>
                </div>

                <div className="metric-divider" />

                {/* 4. Waiting Time */}
                <div className="hero-metric-cell">
                  <span className="metric-large-number">
                    {activeRoute.waiting_time_min != null
                      ? `${Math.round(activeRoute.waiting_time_min)}m`
                      : (activeRoute.transfers === 0 ? '0m' : '~12m')}
                  </span>
                  <span className="metric-small-label">
                    {activeRoute.waiting_time_source === 'COMMUNITY_VERIFIED' && (activeRoute.feedback_count || 0) > 0
                      ? `Community Wait (n=${activeRoute.feedback_count})`
                      : (activeRoute.waiting_time_min != null
                        ? 'Verified Waiting'
                        : (activeRoute.transfers === 0 ? 'Direct Service' : 'Est. Transfer Dwell'))}
                  </span>
                </div>

                {/* 5. Walking / Access Distance */}
                {activeRoute.access_distance_km != null && (
                  <>
                    <div className="metric-divider" />
                    <div className="hero-metric-cell">
                      <span className="metric-large-number">
                        {activeRoute.access_distance_km} km
                      </span>
                      <span className="metric-small-label">Access Distance</span>
                    </div>
                  </>
                )}

                {/* 6. Reliability Criterion */}
                {activeRoute.reliability_score != null && (
                  <>
                    <div className="metric-divider" />
                    <div className="hero-metric-cell">
                      <span className="metric-large-number" style={{ color: '#1D4ED8' }}>
                        {Math.round(activeRoute.reliability_score * 100)}%
                      </span>
                      <span className="metric-small-label" title={activeRoute.buffer_time_min ? `Rec. Buffer: +${Math.round(activeRoute.buffer_time_min)}m` : 'Punctuality Index'}>
                        {activeRoute.reliability_rating ? activeRoute.reliability_rating.replace(' Reliability', '') : 'Reliability'}
                      </span>
                    </div>
                  </>
                )}

                {/* Journey View Toggle */}
                <div className="hero-view-toggle">
                  <button
                    type="button"
                    className="btn-toggle-journey"
                    onClick={() => setShowTimeline(!showTimeline)}
                  >
                    <span>{showTimeline ? 'Hide Map & Timeline' : 'View on Map'}</span>
                    {showTimeline ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
                  </button>
                </div>
              </div>

              {/* Collapsible Journey Details (Real Leaflet Map + Signature Timeline) */}
              {showTimeline && (
                <div className="hero-journey-details">
                  <div className="journey-split-grid">
                    {/* Left: Real Leaflet Map */}
                    <div className="journey-map-col">
                      <RoutezaMap
                        route={activeRoute}
                        allRoutes={routes}
                        activeRouteIndex={activeRouteIndex}
                        onSelectRoute={(idx) => {
                          setActiveRouteIndex(idx);
                        }}
                        originName={recommendation.from}
                        destName={recommendation.to}
                        isLoading={isLoading}
                      />
                    </div>

                    {/* Right: Signature Timeline */}
                    <div className="journey-timeline-col">
                      <div className="timeline-col-header" style={{ marginBottom: '1rem' }}>
                        <Clock size={14} color="var(--color-secondary-teal)" />
                        <span>
                          {isVerifiedRoute ? 'Departure' : 'Estimated Time'} {time} • Intermediate Journey Stages
                        </span>
                      </div>

                      <RoutezaTimeline
                        path={activeRoute.path}
                        transitRouteIds={activeRoute.transit_route_ids || []}
                        transfers={activeRoute.transfers}
                        travelTimeMin={activeRoute.travel_time_min}
                        departureTime={time}
                        originAccess={recommendation.origin_access}
                        destinationAccess={recommendation.destination_access}
                        isAi={isAiRoute || isGeoEstimate}
                      />
                    </div>
                  </div>
                </div>
              )}

              {/* Collapsible Technical & AI Diagnostics Section */}
              <div style={{ borderTop: '1px solid var(--color-border)', background: '#F8FAF9' }}>
                <button
                  type="button"
                  onClick={() => setShowDiagnostics(!showDiagnostics)}
                  style={{
                    width: '100%',
                    padding: '0.75rem 1.5rem',
                    background: 'none',
                    border: 'none',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    cursor: 'pointer',
                    fontSize: '12px',
                    fontWeight: '600',
                    color: 'var(--color-text-secondary)',
                  }}
                >
                  <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <Info size={13} color="var(--color-secondary-teal)" />
                    <span>Technical & Verification Diagnostics</span>
                  </span>
                  {showDiagnostics ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                </button>

                {showDiagnostics && (
                  <div style={{ padding: '0 1.5rem 1.25rem', fontSize: '12px', color: 'var(--color-dark-text)' }}>
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '0.75rem', marginBottom: '0.75rem' }}>
                      <div style={{ background: '#FFFFFF', padding: '0.65rem 0.85rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--color-border)' }}>
                        <div style={{ fontSize: '10px', fontWeight: '700', textTransform: 'uppercase', color: 'var(--color-text-muted)' }}>Calculation Level</div>
                        <div style={{ fontWeight: '700', color: 'var(--color-primary-teal)', marginTop: '2px' }}>{recommendation.level || 'LEVEL 1'}</div>
                      </div>

                      <div style={{ background: '#FFFFFF', padding: '0.65rem 0.85rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--color-border)' }}>
                        <div style={{ fontSize: '10px', fontWeight: '700', textTransform: 'uppercase', color: 'var(--color-text-muted)' }}>Source Code</div>
                        <div style={{ fontWeight: '700', color: 'var(--color-primary-teal)', marginTop: '2px' }}>{activeRoute.source || recommendation.source}</div>
                      </div>

                      <div style={{ background: '#FFFFFF', padding: '0.65rem 0.85rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--color-border)' }}>
                        <div style={{ fontSize: '10px', fontWeight: '700', textTransform: 'uppercase', color: 'var(--color-text-muted)' }}>Validation Status</div>
                        <div style={{ fontWeight: '700', color: 'var(--color-primary-teal)', marginTop: '2px' }}>{activeRoute.validation_status || 'VERIFIED_TRANSIT_GRAPH'}</div>
                      </div>

                      <div style={{ background: '#FFFFFF', padding: '0.65rem 0.85rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--color-border)' }}>
                        <div style={{ fontSize: '10px', fontWeight: '700', textTransform: 'uppercase', color: 'var(--color-text-muted)' }}>Scoring Applied</div>
                        <div style={{ fontWeight: '700', color: 'var(--color-primary-teal)', marginTop: '2px' }}>{recommendation.scoring_mode || preference}</div>
                      </div>

                      {activeRoute.reliability_score != null && (
                        <div style={{ background: '#FFFFFF', padding: '0.65rem 0.85rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--color-border)' }}>
                          <div style={{ fontSize: '10px', fontWeight: '700', textTransform: 'uppercase', color: 'var(--color-text-muted)' }}>Reliability Metrics</div>
                          <div style={{ fontWeight: '700', color: '#1D4ED8', marginTop: '2px' }}>
                            {Math.round(activeRoute.reliability_score * 100)}% • {activeRoute.reliability_rating || 'High'}
                            {activeRoute.buffer_time_min != null ? ` (+${Math.round(activeRoute.buffer_time_min)}m buf)` : ''}
                          </div>
                        </div>
                      )}
                    </div>

                    {/* Calculation Explanation */}
                    {recommendation.calculation_explanation && (
                      <p style={{ fontSize: '11.5px', color: 'var(--color-text-secondary)', lineHeight: '1.4', marginBottom: '0.5rem' }}>
                        <strong>Explanation:</strong> {recommendation.calculation_explanation}
                      </p>
                    )}

                    {/* System Warnings */}
                    {((recommendation.warnings && recommendation.warnings.length > 0) || (activeRoute.warnings && activeRoute.warnings.length > 0)) && (
                      <div style={{ background: '#FEF3C7', border: '1px solid #FDE68A', borderRadius: 'var(--radius-sm)', padding: '0.5rem 0.75rem', marginTop: '0.5rem' }}>
                        <div style={{ fontWeight: '700', color: '#92400E', fontSize: '11px', marginBottom: '2px' }}>System Disclaimers:</div>
                        <ul style={{ paddingLeft: '1.2rem', margin: 0, color: '#78350F', fontSize: '11px' }}>
                          {[...(recommendation.warnings || []), ...(activeRoute.warnings || [])].map((w, idx) => (
                            <li key={idx}>{w}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>

            {/* Alternative Candidate Route Cards */}
            {routes.length > 1 && (
              <div className="routeza-alternatives-section">
                <h3 className="alternatives-heading">Alternative Candidate Journeys ({routes.length})</h3>

                <div className="alternatives-cards-grid">
                  {routes.map((route, idx) => {
                    const isSelected = idx === activeRouteIndex;
                    const isAltGeo =
                      route.source === 'GEOGRAPHIC_ESTIMATE' ||
                      route.validation_status === 'GEOGRAPHIC_ROAD_ESTIMATE';

                    const isAltAi =
                      !isAltGeo &&
                      (route.source === 'AI_CALCULATED' ||
                       route.source === 'AI_ASSISTED' ||
                       (route.status && route.status.startsWith('AI_')));

                    return (
                      <div
                        key={route.route_id}
                        className={`alt-route-card ${isSelected ? 'alt-selected' : ''}`}
                        onClick={() => {
                          setActiveRouteIndex(idx);
                          setShowTimeline(true);
                        }}
                        role="button"
                        tabIndex={0}
                        style={{
                          borderColor: isSelected ? 'var(--color-secondary-teal)' : 'var(--color-border)',
                          backgroundColor: isSelected ? '#F0FDF4' : 'var(--color-bg-card)',
                        }}
                      >
                        <div className="alt-card-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                          <span className="alt-strategy-tag" style={{ fontWeight: '700', color: 'var(--color-primary-teal)', fontSize: '13px' }}>
                            {route.title || `Option ${idx + 1}`}
                          </span>

                          {isAltGeo ? (
                            <span style={{ fontSize: '10px', fontWeight: '700', background: '#FEF3C7', color: '#92400E', padding: '2px 6px', borderRadius: 'var(--radius-pill)' }}>
                              Geographic
                            </span>
                          ) : isAltAi ? (
                            <span style={{ fontSize: '10px', fontWeight: '700', background: '#E0F2FE', color: '#0369A1', padding: '2px 6px', borderRadius: 'var(--radius-pill)' }}>
                              AI-Assisted
                            </span>
                          ) : (
                            <span style={{ fontSize: '10px', fontWeight: '700', background: '#ECFDF5', color: '#065F46', padding: '2px 6px', borderRadius: 'var(--radius-pill)' }}>
                              Verified
                            </span>
                          )}
                        </div>

                        <div className="alt-card-metrics" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '12px', color: 'var(--color-text-secondary)', marginBottom: '0.6rem' }}>
                          <span style={{ fontWeight: '700', color: 'var(--color-dark-text)' }}>
                            {formatHoursMinutes(route.travel_time_min)}
                          </span>
                          <span>•</span>
                          <span>
                            {route.transfers === 0
                              ? 'Direct'
                              : `${route.transfers} transfer${route.transfers > 1 ? 's' : ''}`}
                          </span>
                          <span>•</span>
                          <span style={{ fontWeight: '700', color: 'var(--color-primary-teal)' }} title={getCleanPrice(route).label}>
                            {getCleanPrice(route).amount}
                          </span>
                          {route.reliability_score != null && (
                            <>
                              <span>•</span>
                              <span style={{ color: '#1D4ED8', fontWeight: '700' }} title={route.reliability_rating || 'Reliability Score'}>
                                {Math.round(route.reliability_score * 100)}% Rel.
                              </span>
                            </>
                          )}
                        </div>

                        {/* Route Path Sequence Preview */}
                        <div style={{ fontSize: '11px', color: 'var(--color-text-muted)', marginBottom: '0.75rem', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                          {route.path ? route.path.join(' → ') : ''}
                        </div>

                        {/* View on Map Action Button */}
                        <div style={{ marginTop: 'auto', display: 'flex', justifyContent: 'space-between', alignItems: 'center', paddingTop: '0.4rem', borderTop: '1px solid var(--color-border)' }}>
                          <span style={{ fontSize: '11px', fontWeight: '700', color: isSelected ? 'var(--color-secondary-teal)' : 'var(--color-text-secondary)', display: 'flex', alignItems: 'center', gap: '3px' }}>
                            <Map size={12} />
                            <span>{isSelected ? 'Active on Map' : 'View on Map'}</span>
                          </span>
                          <ArrowRight size={13} color="var(--color-secondary-teal)" />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Crowdsourced Trip Reporting & Self-Learning Reliability Modal */}
      {recommendation && activeRoute && (
        <TripFeedbackModal
          isOpen={feedbackModalOpen}
          onClose={() => setFeedbackModalOpen(false)}
          origin={recommendation.from}
          destination={recommendation.to}
          route={activeRoute}
          departureTime={recommendation.time || time}
          onSubmitted={() => {
            handleSearch(recommendation.from, recommendation.to, date, recommendation.time || time, preference);
          }}
        />
      )}
    </div>
  );
}
