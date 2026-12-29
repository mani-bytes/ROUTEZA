import React, { useState } from 'react';
import {
  Clock,
  IndianRupee,
  Hourglass,
  ArrowLeftRight,
  Navigation,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  MapPin,
  Sparkles,
  HelpCircle,
  ShieldCheck,
  Info
} from 'lucide-react';
import RouteTimeline from './RouteTimeline';

export default function RouteCard({
  route,
  isRecommended = true,
  preference = 'Fastest',
  scoringMode = '',
  originAccess = null,
  destinationAccess = null,
  departureTime = '08:00',
  level = null
}) {
  const [showExplanation, setShowExplanation] = useState(false);

  const isAi = route?.source === 'AI_CALCULATED' || (route?.status && route.status.startsWith('AI_'));

  const formatMetric = (val, suffix = '', fallback = 'Not verified') => {
    if (val === null || val === undefined) return fallback;
    return `${val}${suffix}`;
  };

  const getWhyReasons = () => {
    const reasons = [];
    if (route.transfers === 0) {
      reasons.push('Direct single-bus transit corridor with 0 transfers');
    } else {
      reasons.push(`Contains ${route.transfers} transit transfer(s) across connected network corridors`);
    }

    if (route.travel_time_min !== null) {
      reasons.push(
        `Estimated travel time: ${isAi ? '~' : ''}${route.travel_time_min} min (${
          isAi ? 'AI-estimated transit speed & distance' : 'verified schedule travel time'
        })`
      );
    }

    if (route.access_distance_km !== null && route.access_distance_km > 0) {
      reasons.push(`Connected via straight-line transit access: ${route.access_distance_km} km`);
    }

    if (route.in_vehicle_distance_km !== null) {
      reasons.push(`Estimated transit road corridor distance: ${route.in_vehicle_distance_km} km`);
    }

    if (route.reason) {
      reasons.push(route.reason);
    }

    if (scoringMode && scoringMode.includes('fallback')) {
      reasons.push(`Scoring evaluated under: ${scoringMode}`);
    } else if (preference) {
      reasons.push(`Top-ranked candidate under user preference: ${preference}`);
    }

    return reasons;
  };

  return (
    <article className="recommended-route-hero">
      {/* Top Badge Bar */}
      <div className="hero-route-header-bar">
        <div className="header-left-badges">
          <span className="rec-flag">✦ RECOMMENDED JOURNEY</span>
          <span className="rank-badge">RANK #{route.rank}</span>

          {isAi ? (
            <span className="source-badge source-ai" title="AI-calculated journey bridging rural gaps">
              <Sparkles size={12} />
              ✦ AI-CALCULATED JOURNEY
            </span>
          ) : (
            <span className="source-badge source-validated" title="Direct verified transit network path">
              <ShieldCheck size={12} />
              ✓ VALIDATED TRANSIT
            </span>
          )}
        </div>

        <div className="candidate-id-meta">
          Candidate #{route.route_id}
        </div>
      </div>

      {/* Route Journey Title */}
      <div className="hero-path-header">
        <div className="path-title">
          <span>{route.path[0]}</span>
          <span className="path-arrow">→</span>
          <span>{route.path[route.path.length - 1]}</span>
        </div>

        {route.title && (
          <div className="path-strategy-subtitle">
            {route.title}
          </div>
        )}

        {isAi && (
          <div className="ai-sub-notice">
            <Sparkles size={12} />
            <span>Calculated using available geographic and transit-network information.</span>
          </div>
        )}
      </div>

      {/* Signature Vertical Timeline Component */}
      <div className="timeline-wrapper-card">
        <RouteTimeline
          path={route.path}
          transitRouteIds={route.transit_route_ids || []}
          transfers={route.transfers}
          travelTimeMin={route.travel_time_min}
          departureTime={departureTime}
          originAccess={originAccess}
          destinationAccess={destinationAccess}
          isAi={isAi}
        />
      </div>

      {/* Compact Metrics Row */}
      <div className="metrics-compact-row">
        <div className="metric-cell">
          <div className="metric-val primary-val">
            {isAi ? `~${route.travel_time_min} min` : formatMetric(route.travel_time_min, ' min', 'N/A')}
          </div>
          <div className="metric-tag">
            {isAi ? 'Travel Time (AI-estimated)' : 'Travel Time'}
          </div>
        </div>

        <div className="metric-cell">
          <div className="metric-val">
            {route.transfers}
          </div>
          <div className="metric-tag">
            {route.transfers === 1 ? '1 Transfer' : `${route.transfers} Transfers`}
          </div>
        </div>

        <div className="metric-cell">
          <div className="metric-val">
            {route.access_distance_km !== null && route.access_distance_km !== undefined
              ? `${route.access_distance_km} km`
              : '0.0 km'}
          </div>
          <div className="metric-tag">Access Distance</div>
        </div>

        <div className="metric-cell">
          <div className="metric-val unverified-val">
            {formatMetric(route.fare, ' ₹', 'Not verified')}
          </div>
          <div className="metric-tag">Fare</div>
        </div>

        <div className="metric-cell">
          <div className="metric-val unverified-val">
            {formatMetric(route.waiting_time_min, ' min', 'Not defined')}
          </div>
          <div className="metric-tag">Waiting Time</div>
        </div>

        <div className="metric-cell">
          <div className="metric-val">
            {formatMetric(route.in_vehicle_distance_km, ' km', 'N/A')}
          </div>
          <div className="metric-tag">Road Transit Dist.</div>
        </div>
      </div>

      {/* Why This Route Section */}
      <div className="why-route-container">
        <div className="why-header">
          <CheckCircle2 size={15} color="var(--color-navy-800)" />
          <span>WHY THIS ROUTE?</span>
        </div>
        <ul className="why-bullet-list">
          {getWhyReasons().map((reason, idx) => (
            <li key={idx} className="why-bullet-item">
              <span className="why-check-glyph">✓</span>
              <span>{reason}</span>
            </li>
          ))}
        </ul>
      </div>

      {/* Expandable "HOW WAS THIS ROUTE CALCULATED?" Section */}
      {isAi && (
        <div className="how-calculated-container">
          <button
            type="button"
            className="how-calculated-toggle"
            onClick={() => setShowExplanation(!showExplanation)}
            aria-expanded={showExplanation}
          >
            <div className="how-toggle-left">
              <HelpCircle size={14} color="var(--color-navy-800)" />
              <span>HOW WAS THIS ROUTE CALCULATED?</span>
            </div>
            {showExplanation ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
          </button>

          {showExplanation && (
            <div className="how-calculated-body">
              <p>
                The route was constructed using available location coordinates, transit access points, known transit corridors and connected locations. Values marked as estimated are calculated rather than officially published timetable values.
              </p>
              <div className="calc-formula-note">
                <span>Distance formula: Great-circle Haversine × 1.25 road multiplier</span>
                <span>• Average transit speed: 30 km/h</span>
                <span>• Transfer dwell: 5 min</span>
              </div>
            </div>
          )}
        </div>
      )}
    </article>
  );
}
