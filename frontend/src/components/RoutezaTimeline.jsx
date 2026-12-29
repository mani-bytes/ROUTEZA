import React from 'react';
import { Bus, Navigation, ArrowRight, Clock, MapPin } from 'lucide-react';

export default function RoutezaTimeline({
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

  // Compute realistic segment arrival times based on travel time
  const formatTimeOffset = (baseTime, offsetMinutes) => {
    try {
      const [h, m] = baseTime.split(':').map(Number);
      const totalMinutes = h * 60 + m + offsetMinutes;
      const newH = Math.floor(totalMinutes / 60) % 24;
      const newM = Math.floor(totalMinutes % 60);
      const period = newH >= 12 ? 'PM' : 'AM';
      const displayH = newH % 12 === 0 ? 12 : newH % 12;
      return `${String(displayH).padStart(2, '0')}:${String(newM).padStart(2, '0')} ${period}`;
    } catch {
      return baseTime;
    }
  };

  const totalMinutes = travelTimeMin ? Math.round(travelTimeMin) : 60;
  const stepTime = totalMinutes / (path.length - 1);

  return (
    <div className="routeza-vertical-timeline">
      <div className="timeline-nodes-track">
        {path.map((stop, index) => {
          const isOrigin = index === 0;
          const isDestination = index === path.length - 1;
          const isTransfer = index > 0 && index < path.length - 1;

          const estimatedStopMinutes = Math.round(index * stepTime);
          const stopTimeStr = formatTimeOffset(departureTime, estimatedStopMinutes);

          const currentRouteId = transitRouteIds[index] || transitRouteIds[index - 1] || null;

          // Access connection flags
          const isOriginAccessLeg = isOrigin && originAccess && originAccess.status === 'NEARBY_ACCESS';
          const isDestAccessLeg = index === path.length - 2 && destinationAccess && destinationAccess.status === 'NEARBY_ACCESS';

          return (
            <div key={`${stop}-${index}`} className="timeline-segment-row">
              {/* Left Column: Time */}
              <div className="timeline-time-col">
                <span className="timeline-time-text">{stopTimeStr}</span>
              </div>

              {/* Middle Column: Graphical Node & Spine */}
              <div className="timeline-spine-col">
                <div
                  className={`timeline-node-dot ${
                    isOrigin
                      ? 'node-origin'
                      : isDestination
                      ? 'node-dest'
                      : 'node-transfer'
                  }`}
                />
                {!isDestination && <div className="timeline-spine-line" />}
              </div>

              {/* Right Column: Stop Name & Transit Leg Card */}
              <div className="timeline-details-col">
                <div className="timeline-stop-header">
                  <span className="timeline-stop-title">{stop}</span>
                  {isOrigin && <span className="stop-badge badge-origin">Origin</span>}
                  {isDestination && <span className="stop-badge badge-dest">Destination</span>}
                  {isTransfer && <span className="stop-badge badge-transfer">Transfer Hub</span>}
                </div>

                {!isDestination && (
                  <div className="timeline-segment-card">
                    {isOriginAccessLeg ? (
                      <div className="transit-leg-pill leg-walk">
                        <Navigation size={13} />
                        <span>Walk / Local Access to {originAccess.access_point} ({originAccess.distance_km} km)</span>
                      </div>
                    ) : isDestAccessLeg ? (
                      <div className="transit-leg-pill leg-walk">
                        <Navigation size={13} />
                        <span>Final Access to {destinationAccess.access_point} ({destinationAccess.distance_km} km)</span>
                      </div>
                    ) : (
                      <div className="transit-leg-pill leg-bus">
                        <Bus size={13} />
                        <span>
                          {currentRouteId || (isAi ? 'Transit Network Corridor' : 'Regional Bus Service')}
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
    </div>
  );
}
