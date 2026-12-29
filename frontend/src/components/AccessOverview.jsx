import React from 'react';
import { MapPin, Navigation, Bus, CheckCircle2, Info, ArrowRight } from 'lucide-react';

export default function AccessOverview({
  origin,
  destination,
  originAccess,
  destinationAccess
}) {
  if (!originAccess && !destinationAccess) return null;

  const renderAccessChip = (label, loc, access, isOrigin) => {
    if (!access) return null;

    const locName = loc?.name || (isOrigin ? 'Origin' : 'Destination');
    const locType = loc?.type || 'LOCATION';

    let chipContent = null;

    if (access.status === 'DIRECT_ACCESS') {
      chipContent = (
        <div className="access-chip chip-direct">
          <span className="chip-dot dot-direct" />
          <span className="chip-primary">Direct Transit Hub</span>
          <span className="chip-sub">0.0 km access</span>
        </div>
      );
    } else if (access.status === 'NEARBY_ACCESS') {
      chipContent = (
        <div className="access-chip chip-nearby">
          <span className="chip-dot dot-nearby" />
          <span className="chip-primary">
            Nearby transit via <strong>{access.access_point}</strong>
          </span>
          <span className="chip-sub">{access.distance_km} km straight-line</span>
        </div>
      );
    } else if (access.status === 'NO_ACCESS_FOUND') {
      chipContent = (
        <div className="access-chip chip-sparse">
          <span className="chip-dot dot-sparse" />
          <span className="chip-primary">Sparse local transit zone</span>
          <span className="chip-sub">Nearest stop {access.distance_km ? `~${access.distance_km} km` : '>5 km'}</span>
        </div>
      );
    } else {
      chipContent = (
        <div className="access-chip chip-unmapped">
          <span className="chip-dot dot-unmapped" />
          <span className="chip-primary">Geographic anchor applied</span>
          <span className="chip-sub">Taluk centroid mapping</span>
        </div>
      );
    }

    return (
      <div className="access-endpoint-item">
        <div className="endpoint-meta">
          <div className="endpoint-pin-label">
            <MapPin size={13} color={isOrigin ? 'var(--color-navy-800)' : 'var(--color-terracotta-600)'} />
            <span className="endpoint-role">{label}:</span>
            <strong className="endpoint-name">{locName}</strong>
          </div>
          <span className={`endpoint-badge ${locType === 'VILLAGE' ? 'badge-village' : 'badge-town'}`}>
            {locType === 'VILLAGE' ? 'Village' : 'Town'}
          </span>
        </div>
        {chipContent}
      </div>
    );
  };

  return (
    <div className="accessibility-strip">
      <div className="accessibility-strip-header">
        <Navigation size={14} color="var(--color-navy-800)" />
        <span className="strip-title">TRANSIT ACCESS CONNECTIVITY</span>
        <span className="strip-sub">Straight-line access from Census location to network stop</span>
      </div>

      <div className="accessibility-endpoints-row">
        {renderAccessChip('ORIGIN ACCESS', origin, originAccess, true)}
        <div className="endpoint-arrow-divider">
          <ArrowRight size={16} />
        </div>
        {renderAccessChip('DESTINATION ACCESS', destination, destinationAccess, false)}
      </div>
    </div>
  );
}
