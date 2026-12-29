import React, { useState, useMemo } from 'react';
import { Navigation, Bus, MapPin, Sparkles, ShieldCheck, Compass, Info, ArrowRight } from 'lucide-react';

// Known approximate coordinates for Madurai regional transit hubs & towns
const KNOWN_COORDS = {
  'madurai': { lat: 9.9252, lon: 78.1198 },
  'madurai (m corp.)': { lat: 9.9252, lon: 78.1198 },
  'usilampatti': { lat: 9.9698, lon: 77.7963 },
  'usilampatti (m)': { lat: 9.9698, lon: 77.7963 },
  'thirumangalam': { lat: 9.8241, lon: 77.9863 },
  'thirumangalam (m)': { lat: 9.8241, lon: 77.9863 },
  'vadipatti': { lat: 10.0583, lon: 77.9628 },
  'vadipatti (tp)': { lat: 10.0583, lon: 77.9628 },
  'melur': { lat: 10.0718, lon: 78.3383 },
  'melur (m)': { lat: 10.0718, lon: 78.3383 },
  'poolampatti': { lat: 9.9750, lon: 78.1805 },
  'kidaripatti': { lat: 10.0718, lon: 78.3150 },
  'kovilthenkarai': { lat: 10.0472, lon: 78.0418 },
  'sholavandan': { lat: 10.0232, lon: 77.9625 },
  'sholavandan (tp)': { lat: 10.0232, lon: 77.9625 },
  'alanganallur': { lat: 10.0436, lon: 78.0934 },
  'alanganallur (tp)': { lat: 10.0436, lon: 78.0934 },
  'palamedu': { lat: 10.1087, lon: 78.1189 },
  'palamedu (tp)': { lat: 10.1087, lon: 78.1189 },
  'nilakottai': { lat: 10.1636, lon: 77.8596 },
  'batlagundu': { lat: 10.1578, lon: 77.7600 },
  'dindigul': { lat: 10.3673, lon: 77.9803 },
  'ezhumalai': { lat: 9.8450, lon: 77.7470 },
  'sivakasi': { lat: 9.4533, lon: 77.7946 },
  'surappatti': { lat: 9.9617, lon: 77.8433 },
  'valaichcherippatti': { lat: 10.0718, lon: 78.3383 }
};

export default function TransitMap({
  route,
  originAccess,
  destinationAccess,
  source = 'VALIDATED_ROUTE',
  level = 'LEVEL 1: VALIDATED ROUTE'
}) {
  const [activeStop, setActiveStop] = useState(null);

  const path = route?.path || [];
  const isAi = source === 'AI_CALCULATED' || route?.source === 'AI_CALCULATED';

  // Compute layout coordinates for SVG rendering (Geographic when available, Schematic fallback)
  const mapData = useMemo(() => {
    if (!path || path.length === 0) return { nodes: [], isGeographic: false };

    let hasAllCoords = true;
    const rawNodes = path.map((name, idx) => {
      const lower = name.toLowerCase().trim();
      const coord = KNOWN_COORDS[lower];
      if (!coord) hasAllCoords = false;
      return {
        name,
        index: idx,
        coord: coord || null,
        isOrigin: idx === 0,
        isDestination: idx === path.length - 1,
        isTransfer: idx > 0 && idx < path.length - 1
      };
    });

    const width = 540;
    const height = 380;
    const padding = 65;

    // Geographic Projection
    if (hasAllCoords && rawNodes.length >= 2) {
      const lats = rawNodes.map((n) => n.coord.lat);
      const lons = rawNodes.map((n) => n.coord.lon);
      const minLat = Math.min(...lats);
      const maxLat = Math.max(...lats);
      const minLon = Math.min(...lons);
      const maxLon = Math.max(...lons);

      const latSpan = Math.max(maxLat - minLat, 0.05);
      const lonSpan = Math.max(maxLon - minLon, 0.05);

      const projected = rawNodes.map((node) => {
        // Lon -> X, Lat -> Y (inverted)
        const x = padding + ((node.coord.lon - minLon) / lonSpan) * (width - 2 * padding);
        const y = height - padding - ((node.coord.lat - minLat) / latSpan) * (height - 2 * padding);
        return { ...node, x, y };
      });

      return { nodes: projected, isGeographic: true, width, height };
    }

    // Schematic Transit Projection (Clean geometric bezier transit corridor)
    const count = rawNodes.length;
    const projected = rawNodes.map((node, idx) => {
      const t = count === 1 ? 0.5 : idx / (count - 1);
      // Smooth S-curve schematic layout
      const x = padding + t * (width - 2 * padding);
      const sinOffset = Math.sin(t * Math.PI) * 55;
      const y = padding + t * (height - 2 * padding) + (idx % 2 === 1 ? sinOffset : -sinOffset * 0.4);
      return { ...node, x, y };
    });

    return { nodes: projected, isGeographic: false, width, height };
  }, [path]);

  if (!path || path.length < 2) {
    return (
      <div className="transit-map-empty">
        <Bus size={28} color="var(--color-text-muted)" />
        <p>Select origin and destination to visualize transit corridor.</p>
      </div>
    );
  }

  const { nodes, isGeographic, width, height } = mapData;

  // Build SVG path string for transit corridor
  const linePathD = nodes.reduce((acc, node, idx) => {
    if (idx === 0) return `M ${node.x} ${node.y}`;
    const prev = nodes[idx - 1];
    const midX = (prev.x + node.x) / 2;
    const midY = (prev.y + node.y) / 2;
    return `${acc} Q ${prev.x} ${midY}, ${node.x} ${node.y}`;
  }, '');

  return (
    <div className="transit-map-card">
      {/* Map Header Bar */}
      <div className="transit-map-header">
        <div className="map-title-wrap">
          <Compass size={16} color="var(--color-navy-800)" />
          <span className="map-title">TRANSIT ROUTE VISUALIZATION</span>
        </div>

        <div className="map-badge-wrap">
          {isAi ? (
            <span className="map-status-pill map-status-ai" title="AI-calculated journey bridging network corridors">
              <Sparkles size={11} />
              ✦ AI-CALCULATED
            </span>
          ) : (
            <span className="map-status-pill map-status-validated" title="Direct verified transit network path">
              <ShieldCheck size={11} />
              ✓ VALIDATED TRANSIT
            </span>
          )}

          <span className="map-view-label">
            {isGeographic ? 'Geographic projection' : 'Schematic transit view'}
          </span>
        </div>
      </div>

      {/* Interactive SVG Canvas */}
      <div className="transit-map-viewport">
        <svg
          viewBox={`0 0 ${width} ${height}`}
          className="transit-map-svg"
          preserveAspectRatio="xMidYMid meet"
        >
          <defs>
            {/* Subtle grid pattern */}
            <pattern id="map-grid" width="30" height="30" patternUnits="userSpaceOnUse">
              <path d="M 30 0 L 0 0 0 30" fill="none" stroke="#E5E1D8" strokeWidth="0.75" strokeDasharray="2,2" />
            </pattern>

            {/* Gradient for Transit Line */}
            <linearGradient id="corridor-gradient" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="var(--color-navy-800)" />
              <stop offset="50%" stopColor="var(--color-navy-700)" />
              <stop offset="100%" stopColor="var(--color-terracotta-600)" />
            </linearGradient>

            {/* Directional Chevron Marker */}
            <marker id="arrow" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
              <path d="M 0 1.5 L 7 5 L 0 8.5 z" fill="var(--color-navy-800)" />
            </marker>
          </defs>

          {/* Background Grid */}
          <rect width={width} height={height} fill="url(#map-grid)" />

          {/* Subtle Outer Boundary & Compass Tag */}
          <rect x="8" y="8" width={width - 16} height={height - 16} fill="none" stroke="var(--color-border-subtle)" strokeWidth="1" rx="6" />

          {/* Transit Corridor Shadow / Glow */}
          <path
            d={linePathD}
            fill="none"
            stroke="rgba(20, 33, 61, 0.08)"
            strokeWidth="12"
            strokeLinecap="round"
            strokeLinejoin="round"
          />

          {/* Active Transit Corridor Line */}
          <path
            d={linePathD}
            fill="none"
            stroke="url(#corridor-gradient)"
            strokeWidth="4.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          />

          {/* Directional Chevrons along Corridor Segments */}
          {nodes.slice(0, nodes.length - 1).map((node, idx) => {
            const nextNode = nodes[idx + 1];
            const midX = (node.x + nextNode.x) / 2;
            const midY = (node.y + nextNode.y) / 2;
            const angle = Math.atan2(nextNode.y - node.y, nextNode.x - node.x) * (180 / Math.PI);

            return (
              <g key={`arrow-${idx}`} transform={`translate(${midX}, ${midY}) rotate(${angle})`}>
                <polygon points="-4,-4 5,0 -4,4" fill="var(--color-terracotta-600)" />
              </g>
            );
          })}

          {/* Render Route Nodes */}
          {nodes.map((node, idx) => {
            const isHovered = activeStop === node.name;
            const isOrigin = node.isOrigin;
            const isDestination = node.isDestination;

            return (
              <g
                key={`node-${idx}`}
                className="map-node-group"
                onMouseEnter={() => setActiveStop(node.name)}
                onMouseLeave={() => setActiveStop(null)}
                style={{ cursor: 'pointer' }}
              >
                {/* Outer Ring for Origin & Destination */}
                {isOrigin && (
                  <circle
                    cx={node.x}
                    cy={node.y}
                    r={isHovered ? 16 : 13}
                    fill="rgba(15, 27, 51, 0.12)"
                    stroke="var(--color-navy-800)"
                    strokeWidth="2"
                    strokeDasharray="3,2"
                  />
                )}

                {isDestination && (
                  <circle
                    cx={node.x}
                    cy={node.y}
                    r={isHovered ? 16 : 13}
                    fill="rgba(217, 83, 30, 0.14)"
                    stroke="var(--color-terracotta-600)"
                    strokeWidth="2"
                    strokeDasharray="3,2"
                  />
                )}

                {/* Core Node Circle */}
                <circle
                  cx={node.x}
                  cy={node.y}
                  r={isOrigin || isDestination ? 8 : 6}
                  fill={
                    isOrigin
                      ? 'var(--color-navy-900)'
                      : isDestination
                      ? 'var(--color-terracotta-600)'
                      : '#FFFFFF'
                  }
                  stroke={
                    isOrigin
                      ? '#FFFFFF'
                      : isDestination
                      ? '#FFFFFF'
                      : 'var(--color-navy-800)'
                  }
                  strokeWidth={isOrigin || isDestination ? 2.5 : 2}
                />

                {/* Stop Label Banner */}
                <g transform={`translate(${node.x}, ${node.y + (idx % 2 === 0 ? 19 : -16)})`}>
                  <rect
                    x={-((node.name.length * 6.5) / 2) - 6}
                    y="-9"
                    width={node.name.length * 6.5 + 12}
                    height="18"
                    rx="4"
                    fill={isHovered ? 'var(--color-navy-900)' : '#FFFFFF'}
                    stroke="var(--color-border-strong)"
                    strokeWidth="1"
                    filter="drop-shadow(0px 1px 2px rgba(0,0,0,0.06))"
                  />
                  <text
                    x="0"
                    y="3"
                    textAnchor="middle"
                    fill={isHovered ? '#FFFFFF' : 'var(--color-navy-950)'}
                    fontSize="10"
                    fontWeight={isOrigin || isDestination ? '700' : '600'}
                    fontFamily="Inter, system-ui, sans-serif"
                  >
                    {node.name}
                  </text>
                </g>
              </g>
            );
          })}
        </svg>

        {/* Hover Info Tooltip */}
        {activeStop && (
          <div className="map-tooltip">
            <strong>{activeStop}</strong>
            <span>Transit Point in Corridor</span>
          </div>
        )}
      </div>

      {/* Map Footer & Legend */}
      <div className="transit-map-footer">
        <div className="map-legend">
          <div className="legend-item">
            <span className="legend-dot legend-origin" />
            <span>Origin</span>
          </div>
          <div className="legend-item">
            <span className="legend-dot legend-transfer" />
            <span>Hub / Transfer</span>
          </div>
          <div className="legend-item">
            <span className="legend-dot legend-dest" />
            <span>Destination</span>
          </div>
          <div className="legend-item">
            <span className="legend-line" />
            <span>Corridor Path</span>
          </div>
        </div>

        <div className="map-meta-note">
          <Info size={12} />
          <span>{path.length} stops • {path.length > 2 ? `${path.length - 2} transit transfers` : 'Direct leg'}</span>
        </div>
      </div>
    </div>
  );
}
