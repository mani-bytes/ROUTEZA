import React, { useEffect, useRef, useState, useMemo } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import {
  Compass,
  Layers,
  Info,
  Maximize2,
  AlertTriangle,
  Loader2,
  MapPin,
  CheckCircle2,
  Sparkles,
  HelpCircle
} from 'lucide-react';

/**
 * Creates custom SVG HTML DivIcons to avoid Leaflet missing PNG asset issues
 * and match ROUTEZA's teal & coral design system.
 */
function createCustomPinIcon(type, label = '') {
  let bg = '#0F766E';
  let border = '#FFFFFF';
  let innerDot = '#34D399';
  let size = 32;

  if (type === 'origin') {
    bg = '#073B3A';
    innerDot = '#34D399';
  } else if (type === 'destination') {
    bg = '#DC2626';
    innerDot = '#FCA5A5';
  } else if (type === 'transfer') {
    bg = '#D97706';
    innerDot = '#FDE68A';
    size = 24;
  } else {
    // Intermediate stop
    bg = '#0F766E';
    innerDot = '#FFFFFF';
    size = 20;
  }

  const html = `
    <div style="
      position: relative;
      width: ${size}px;
      height: ${size}px;
      display: flex;
      align-items: center;
      justify-content: center;
      background: ${bg};
      border: 2px solid ${border};
      border-radius: 50%;
      box-shadow: 0 2px 6px rgba(0,0,0,0.3);
      cursor: pointer;
    ">
      <div style="
        width: ${Math.round(size * 0.4)}px;
        height: ${Math.round(size * 0.4)}px;
        background: ${innerDot};
        border-radius: 50%;
      "></div>
    </div>
  `;

  return L.divIcon({
    className: `routeza-leaflet-marker marker-${type}`,
    html,
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
    popupAnchor: [0, -size / 2 - 4],
  });
}

export default function RoutezaMap({
  route,
  allRoutes = [],
  activeRouteIndex = 0,
  onSelectRoute,
  originName = '',
  destName = '',
  isLoading = false
}) {
  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const layersGroupRef = useRef(null);
  const [mapError, setMapError] = useState(null);
  const [showLegend, setShowLegend] = useState(true);

  // Determine route level and verification status
  const isAiRoute =
    route?.source === 'AI_ASSISTED' ||
    route?.source === 'AI_CALCULATED' ||
    (route?.status && route.status.startsWith('AI_'));

  const isGeoEstimate =
    route?.source === 'GEOGRAPHIC_ESTIMATE' ||
    route?.validation_status === 'GEOGRAPHIC_ROAD_ESTIMATE' ||
    route?.status === 'GEOGRAPHIC_ROAD_ESTIMATE';

  // 1. Initialize Leaflet Map once
  useEffect(() => {
    if (!mapContainerRef.current) return;

    if (!mapInstanceRef.current) {
      try {
        const map = L.map(mapContainerRef.current, {
          center: [9.9252, 78.1198], // Madurai regional center
          zoom: 11,
          zoomControl: true,
          scrollWheelZoom: true,
        });

        // Add OpenStreetMap TileLayer
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
          attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap</a> contributors',
          maxZoom: 18,
        }).addTo(map);

        const group = L.featureGroup().addTo(map);
        layersGroupRef.current = group;
        mapInstanceRef.current = map;
      } catch (err) {
        console.error('Failed to initialize Leaflet map:', err);
        setMapError('Unable to initialize interactive map.');
      }
    }

    return () => {
      // Map cleanup on unmount
      if (mapInstanceRef.current) {
        mapInstanceRef.current.remove();
        mapInstanceRef.current = null;
        layersGroupRef.current = null;
      }
    };
  }, []);

  // Invalidate map size on container layout changes to prevent gray or misplaced tiles
  useEffect(() => {
    if (!mapContainerRef.current) return;
    const ro = new ResizeObserver(() => {
      if (mapInstanceRef.current) {
        mapInstanceRef.current.invalidateSize();
      }
    });
    ro.observe(mapContainerRef.current);
    return () => {
      ro.disconnect();
    };
  }, []);

  // 2. Render route polylines and markers whenever route or candidates change
  useEffect(() => {
    const map = mapInstanceRef.current;
    const group = layersGroupRef.current;
    if (!map || !group) return;

    map.invalidateSize();
    group.clearLayers();
    setMapError(null);

    if (!route) return;

    const allCoordinatePoints = [];

    // Helper: draw a single route polyline
    const drawRoutePolyline = (r, isCurrentActive, index) => {
      let coords = [];

      // A. Prefer high-fidelity geometry polyline if provided by backend (OSRM / path)
      if (r.geometry && Array.isArray(r.geometry) && r.geometry.length >= 2) {
        coords = r.geometry.map((pt) => [pt[0], pt[1]]);
      } else if (r.waypoints && Array.isArray(r.waypoints) && r.waypoints.length >= 2) {
        // B. Fallback to sequence of validated waypoints
        coords = r.waypoints
          .filter((wp) => wp.latitude != null && wp.longitude != null)
          .map((wp) => [wp.latitude, wp.longitude]);
      }

      if (coords.length < 2) return null;

      // Color and stroke based on route source
      let lineColor = '#0F766E'; // Deep teal for validated
      let dashPattern = null;
      let opacity = isCurrentActive ? 0.95 : 0.4;
      let weight = isCurrentActive ? 5 : 3;

      const rIsGeo =
        r.source === 'GEOGRAPHIC_ESTIMATE' ||
        r.validation_status === 'GEOGRAPHIC_ROAD_ESTIMATE' ||
        r.status === 'GEOGRAPHIC_ROAD_ESTIMATE';

      const rIsAi =
        r.source === 'AI_ASSISTED' ||
        r.source === 'AI_CALCULATED' ||
        (r.status && r.status.startsWith('AI_'));

      if (rIsGeo) {
        lineColor = isCurrentActive ? '#D97706' : '#94A3B8'; // Amber
        dashPattern = '8, 8';
      } else if (rIsAi) {
        lineColor = isCurrentActive ? '#0284C7' : '#94A3B8'; // Sky blue / Teal
        dashPattern = '6, 6';
      } else if (!isCurrentActive) {
        lineColor = '#64748B'; // Muted slate for other alternatives
      }

      const polyline = L.polyline(coords, {
        color: lineColor,
        weight,
        opacity,
        dashArray: dashPattern,
        lineCap: 'round',
        lineJoin: 'round',
      });

      // Allow clicking on inactive alternative routes on map to select them
      if (!isCurrentActive && onSelectRoute) {
        polyline.on('click', () => onSelectRoute(index));
        polyline.bindTooltip(r.title || `Alternative ${index + 1}`, {
          sticky: true,
          className: 'routeza-map-tooltip',
        });
      }

      polyline.addTo(group);

      if (isCurrentActive) {
        coords.forEach((c) => allCoordinatePoints.push(c));
      }

      return polyline;
    };

    // Draw inactive alternatives first (underneath active route)
    if (allRoutes && allRoutes.length > 1) {
      allRoutes.forEach((alt, idx) => {
        if (idx !== activeRouteIndex) {
          drawRoutePolyline(alt, false, idx);
        }
      });
    }

    // Draw active selected route
    const activePolyline = drawRoutePolyline(route, true, activeRouteIndex);

    // Render Markers for Waypoints / Stops
    const waypoints = route.waypoints || [];
    let validWaypointCount = 0;

    waypoints.forEach((wp, wIdx) => {
      if (wp.latitude != null && wp.longitude != null) {
        validWaypointCount++;
        const isFirst = wIdx === 0;
        const isLast = wIdx === waypoints.length - 1;
        const type = isFirst ? 'origin' : isLast ? 'destination' : 'intermediate';

        const marker = L.marker([wp.latitude, wp.longitude], {
          icon: createCustomPinIcon(type),
          zIndexOffset: isFirst || isLast ? 1000 : 500,
        });

        const stopTypeLabel = isFirst ? 'Starting Location' : isLast ? 'Destination' : 'Intermediate Transit Stop';
        const verifyLabel = wp.is_verified ? 'Validated Coordinates' : 'Geographic Anchor';

        marker.bindPopup(`
          <div style="font-family: Inter, sans-serif; font-size: 13px; line-height: 1.4; color: #102A2A; min-width: 140px;">
            <div style="font-size: 11px; font-weight: 700; text-transform: uppercase; color: #647474; margin-bottom: 2px;">
              ${stopTypeLabel}
            </div>
            <div style="font-size: 14px; font-weight: 700; color: #073B3A; margin-bottom: 4px;">
              ${wp.name}
            </div>
            <div style="font-size: 11px; color: #0F766E;">
              ${verifyLabel}
            </div>
          </div>
        `);

        marker.addTo(group);
        allCoordinatePoints.push([wp.latitude, wp.longitude]);
      }
    });

    // Check if coordinates were missing
    if (allCoordinatePoints.length === 0) {
      setMapError('Geographic coordinates are unavailable for this journey. Unable to display polyline on map.');
      return;
    }

    // Fit Map View Bounds with smooth animation
    try {
      const bounds = L.latLngBounds(allCoordinatePoints);
      if (bounds.isValid()) {
        map.fitBounds(bounds, {
          padding: [45, 45],
          maxZoom: 14,
          animate: true,
        });
      }
    } catch (fitErr) {
      console.warn('Could not fit bounds on map:', fitErr);
    }
  }, [route, allRoutes, activeRouteIndex, onSelectRoute]);

  const handleRecenter = () => {
    const map = mapInstanceRef.current;
    const group = layersGroupRef.current;
    if (map && group) {
      try {
        const bounds = group.getBounds();
        if (bounds.isValid()) {
          map.fitBounds(bounds, { padding: [45, 45], maxZoom: 14 });
        }
      } catch (e) {
        // Ignore
      }
    }
  };

  return (
    <div className="routeza-map-card">
      {/* Map Header Toolbar */}
      <div className="map-card-header">
        <div className="map-badge-label">
          <Compass size={14} color="var(--color-secondary-teal)" />
          <span>
            {isGeoEstimate
              ? 'Geographic Road Path'
              : isAiRoute
              ? 'AI-Assisted Corridor'
              : 'Interactive Transit Map'}
          </span>
        </div>

        <div className="map-actions-group" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <button
            type="button"
            className="btn-map-control-sm"
            onClick={handleRecenter}
            title="Fit route in view"
            style={{
              background: 'none',
              border: '1px solid var(--color-border)',
              borderRadius: 'var(--radius-xs)',
              padding: '2px 6px',
              fontSize: '11px',
              fontWeight: '600',
              color: 'var(--color-dark-text)',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '3px'
            }}
          >
            <Maximize2 size={11} />
            <span>Fit Route</span>
          </button>

          <button
            type="button"
            className="btn-map-control-sm"
            onClick={() => setShowLegend(!showLegend)}
            title="Toggle Legend"
            style={{
              background: 'none',
              border: '1px solid var(--color-border)',
              borderRadius: 'var(--radius-xs)',
              padding: '2px 6px',
              fontSize: '11px',
              fontWeight: '600',
              color: 'var(--color-dark-text)',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '3px'
            }}
          >
            <Layers size={11} />
            <span>Legend</span>
          </button>
        </div>
      </div>

      {/* Map Viewport */}
      <div className="routeza-map-viewport-wrapper" style={{ position: 'relative', width: '100%', backgroundColor: '#EDF5F2' }}>
        {/* Leaflet DOM container */}
        <div
          ref={mapContainerRef}
          style={{ width: '100%', height: '100%', zIndex: 1 }}
          aria-label="Interactive Leaflet transit map"
        />

        {/* Loading Overlay */}
        {isLoading && (
          <div
            style={{
              position: 'absolute',
              inset: 0,
              backgroundColor: 'rgba(255, 255, 255, 0.75)',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              zIndex: 1000,
              backdropFilter: 'blur(2px)',
            }}
          >
            <Loader2 size={24} className="routeza-spin" color="var(--color-secondary-teal)" />
            <span style={{ fontSize: '12px', fontWeight: '600', color: 'var(--color-primary-teal)', marginTop: '6px' }}>
              Updating route map...
            </span>
          </div>
        )}

        {/* Missing Coordinates / Error State */}
        {mapError && (
          <div
            style={{
              position: 'absolute',
              inset: '1rem',
              backgroundColor: '#FFFFFF',
              border: '1px solid var(--color-border)',
              borderRadius: 'var(--radius-sm)',
              boxShadow: 'var(--shadow-card)',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              padding: '1.5rem',
              textAlign: 'center',
              zIndex: 900,
            }}
          >
            <AlertTriangle size={28} color="#D97706" style={{ marginBottom: '8px' }} />
            <span style={{ fontSize: '13px', fontWeight: '700', color: 'var(--color-dark-text)' }}>
              Map Geometry Unavailable
            </span>
            <p style={{ fontSize: '12px', color: 'var(--color-text-secondary)', marginTop: '4px', maxWidth: '300px' }}>
              {mapError}
            </p>
          </div>
        )}

        {/* Map Legend Overlay */}
        {showLegend && !mapError && (
          <div
            style={{
              position: 'absolute',
              bottom: '10px',
              right: '10px',
              backgroundColor: 'rgba(255, 255, 255, 0.95)',
              border: '1px solid var(--color-border)',
              borderRadius: 'var(--radius-sm)',
              padding: '8px 10px',
              fontSize: '11px',
              boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
              zIndex: 800,
              maxWidth: '230px',
              lineHeight: '1.3',
            }}
          >
            <div style={{ fontWeight: '700', color: 'var(--color-primary-teal)', marginBottom: '5px' }}>
              Routeza Legend
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '3px' }}>
              <span style={{ display: 'inline-block', width: '10px', height: '10px', borderRadius: '50%', background: '#073B3A', border: '1px solid #34D399' }} />
              <span>Origin</span>
              <span style={{ display: 'inline-block', width: '10px', height: '10px', borderRadius: '50%', background: '#DC2626', border: '1px solid #FCA5A5', marginLeft: '6px' }} />
              <span>Destination</span>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '3px' }}>
              <span style={{ display: 'inline-block', width: '12px', height: '3px', background: '#0F766E' }} />
              <span>Verified Bus Route</span>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '3px' }}>
              <span style={{ display: 'inline-block', width: '12px', height: '3px', background: '#0284C7', borderTop: '2px dashed #0284C7' }} />
              <span>AI-Assisted Corridor</span>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '5px' }}>
              <span style={{ display: 'inline-block', width: '12px', height: '3px', background: '#D97706', borderTop: '2px dashed #D97706' }} />
              <span>Geographic Estimate</span>
            </div>

            <div style={{ borderTop: '1px solid var(--color-border)', paddingTop: '4px', fontSize: '9.5px', color: 'var(--color-text-muted)' }}>
              OSRM road path; bus connectivity confirmed only with transit data.
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
