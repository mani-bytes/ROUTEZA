import React from 'react';
import { Bus, Navigation, ArrowDownRight, Clock, MapPin, CheckCircle2 } from 'lucide-react';

export default function RouteTimeline({
  path = [],
  transitRouteIds = [],
  transfers = 0,
  travelTimeMin = null,
  departureTime = '08:00',
  originAccess = null,
  destinationAccess = null,
  isAi = false
}) {
  if (!path || path.length < 2) return null;

  return (
    <div className="signature-timeline">
      {/* Timeline Header: Departure Time */}
      <div className="timeline-departure-time">
        <Clock size={13} color="var(--color-navy-800)" />
        <span>Departure: <strong>{departureTime}</strong></span>
      </div>

      <div className="timeline-flow">
        {path.map((stop, index) => {
          const isOrigin = index === 0;
          const isDestination = index === path.length - 1;
          const isTransfer = index > 0 && index < path.length - 1;

          const currentRouteId = transitRouteIds[index] || transitRouteIds[index - 1] || null;
          const prevRouteId = index > 0 ? transitRouteIds[index - 1] : null;

          // Rural Village access connection legs
          const isOriginAccessLeg = isOrigin && originAccess && originAccess.status === 'NEARBY_ACCESS';
          const isDestAccessLeg = index === path.length - 2 && destinationAccess && destinationAccess.status === 'NEARBY_ACCESS';

          return (
            <div key={`${stop}-${index}`} className="timeline-station-block">
              {/* Vertical Track Column */}
              <div className="station-track">
                {isOrigin ? (
                  <div className="node-marker origin-marker" title="Origin" />
                ) : isDestination ? (
                  <div className="node-marker dest-marker" title="Destination" />
                ) : (
                  <div className="node-marker transfer-marker" title="Transit Transfer Point" />
                )}
                {!isDestination && <div className="station-stem" />}
              </div>

              {/* Station Info Column */}
              <div className="station-info">
                <div className="station-header-row">
                  <span className="station-name">{stop}</span>
                  {isOrigin && <span className="station-role-tag origin-tag">ORIGIN</span>}
                  {isDestination && <span className="station-role-tag dest-tag">DESTINATION</span>}
                  {isTransfer && <span className="station-role-tag transfer-tag">TRANSIT TRANSFER</span>}
                </div>

                {/* Subtext info for station */}
                {isOrigin && (
                  <div className="station-subtext">
                    Journey starting point • Departure scheduled
                  </div>
                )}

                {isDestination && (
                  <div className="station-subtext">
                    Journey final destination reached
                  </div>
                )}

                {isTransfer && (
                  <div className="station-subtext">
                    Transfer between network corridors
                  </div>
                )}

                {/* Connection Leg (Bus corridor or Walking access) */}
                {!isDestination && (
                  <div className="timeline-leg-card">
                    {isOriginAccessLeg ? (
                      <div className="leg-pill access-pill">
                        <Navigation size={13} />
                        <span>
                          Transit Access Link to <strong>{originAccess.access_point}</strong> (~{originAccess.distance_km} km straight-line)
                        </span>
                      </div>
                    ) : isDestAccessLeg ? (
                      <div className="leg-pill access-pill">
                        <Navigation size={13} />
                        <span>
                          Final Destination Link from <strong>{destinationAccess.access_point}</strong> (~{destinationAccess.distance_km} km straight-line)
                        </span>
                      </div>
                    ) : (
                      <div className="leg-pill bus-pill">
                        <Bus size={13} />
                        <span>
                          <strong>{transitRouteIds[index] || (isAi ? 'Transit Network Corridor' : 'TNSTC Bus Service')}</strong>
                          {isTransfer ? ' • Connecting Leg' : ' • Direct Transit Corridor'}
                        </span>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* Timeline Footer Summary Strip */}
      <div className="timeline-summary-bar">
        <div className="summary-metric">
          <span className="metric-figure">{travelTimeMin ? `${isAi ? '~' : ''}${travelTimeMin} min` : 'Time N/A'}</span>
          <span className="metric-caption">{isAi ? 'AI-estimated travel' : 'Transit travel time'}</span>
        </div>
        <div className="summary-divider">•</div>
        <div className="summary-metric">
          <span className="metric-figure">{transfers} transfer{transfers === 1 ? '' : 's'}</span>
          <span className="metric-caption">{transfers === 0 ? 'Direct connection' : 'Inter-corridor switches'}</span>
        </div>
        <div className="summary-divider">•</div>
        <div className="summary-metric">
          <span className="metric-figure">{path.length} stops</span>
          <span className="metric-caption">Waypoints</span>
        </div>
      </div>
    </div>
  );
}
