import React, { useState } from 'react';
import { Bus, ChevronDown, ChevronUp, Sparkles, ShieldCheck, ArrowRight, Clock, Navigation } from 'lucide-react';
import RouteTimeline from './RouteTimeline';

export default function AlternativeRoutes({
  routes = [],
  originAccess = null,
  destinationAccess = null,
  departureTime = '08:00'
}) {
  const [expandedId, setExpandedId] = useState(null);

  if (!routes || routes.length === 0) return null;

  const toggleExpand = (routeId) => {
    setExpandedId((prev) => (prev === routeId ? null : routeId));
  };

  return (
    <div className="alt-routes-wrapper">
      <div className="alt-routes-title-row">
        <Bus size={17} color="var(--color-navy-800)" />
        <h3 className="alt-routes-title">
          OTHER POSSIBLE JOURNEYS ({routes.length})
        </h3>
        <span className="alt-routes-subtitle">Alternative network corridors ranked by preference</span>
      </div>

      <div className="alt-cards-list">
        {routes.map((route) => {
          const isExpanded = expandedId === route.route_id;
          const isAi = route.source === 'AI_CALCULATED' || (route.status && route.status.startsWith('AI_'));

          return (
            <div key={route.route_id} className={`alt-compact-card ${isExpanded ? 'alt-card-open' : ''}`}>
              {/* Compact Clickable Summary Row */}
              <div
                className="alt-card-header-bar"
                onClick={() => toggleExpand(route.route_id)}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    toggleExpand(route.route_id);
                  }
                }}
              >
                <div className="alt-header-left">
                  <span className="alt-rank-tag">#{route.rank}</span>
                  <div className="alt-name-group">
                    <span className="alt-title-text">{route.title || route.path.join(' → ')}</span>
                    <span className="alt-path-sub">{route.path[0]} → {route.path[route.path.length - 1]}</span>
                  </div>
                </div>

                <div className="alt-header-right">
                  <div className="alt-metrics-summary">
                    <span className="alt-time-pill">
                      {route.travel_time_min ? `${isAi ? '~' : ''}${route.travel_time_min} min` : 'Time N/A'}
                    </span>
                    <span className="alt-dot">•</span>
                    <span className="alt-transfers-pill">
                      {route.transfers} transfer{route.transfers === 1 ? '' : 's'}
                    </span>
                    <span className="alt-dot">•</span>
                    <span className="alt-score-pill">Score: {route.score}</span>
                  </div>

                  {isAi ? (
                    <span className="source-badge source-ai compact-source" title="AI-calculated route">
                      <Sparkles size={10} />
                      ✦ AI-CALCULATED
                    </span>
                  ) : (
                    <span className="source-badge source-validated compact-source" title="Validated transit path">
                      <ShieldCheck size={10} />
                      ✓ VALIDATED
                    </span>
                  )}

                  <div className="alt-chevron-btn">
                    {isExpanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
                  </div>
                </div>
              </div>

              {/* Expandable Details Section */}
              {isExpanded && (
                <div className="alt-expanded-body">
                  <div className="alt-timeline-container">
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

                  {/* Compact Metrics Row for Alternative Route */}
                  <div className="metrics-compact-row alt-metrics-grid">
                    <div className="metric-cell">
                      <div className="metric-val primary-val">
                        {route.travel_time_min ? `${isAi ? '~' : ''}${route.travel_time_min} min` : 'N/A'}
                      </div>
                      <div className="metric-tag">{isAi ? 'Estimated Time' : 'Travel Time'}</div>
                    </div>

                    <div className="metric-cell">
                      <div className="metric-val">{route.transfers}</div>
                      <div className="metric-tag">Transfers</div>
                    </div>

                    <div className="metric-cell">
                      <div className="metric-val">
                        {route.access_distance_km ? `${route.access_distance_km} km` : '0.0 km'}
                      </div>
                      <div className="metric-tag">Access Distance</div>
                    </div>

                    <div className="metric-cell">
                      <div className="metric-val unverified-val">
                        {route.fare !== null && route.fare !== undefined ? `₹${route.fare}` : 'Not verified'}
                      </div>
                      <div className="metric-tag">Fare</div>
                    </div>

                    <div className="metric-cell">
                      <div className="metric-val unverified-val">
                        {route.waiting_time_min !== null && route.waiting_time_min !== undefined
                          ? `${route.waiting_time_min} min`
                          : 'Not defined'}
                      </div>
                      <div className="metric-tag">Waiting Time</div>
                    </div>
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
