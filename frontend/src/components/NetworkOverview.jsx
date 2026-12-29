import React, { useState, useEffect } from 'react';
import { Network, MapPin, Bus, Search, Layers, Compass, ExternalLink } from 'lucide-react';
import { fetchCoverage } from '../services/api';

export default function NetworkOverview({ locations = [], onSelectStop }) {
  const [filter, setFilter] = useState('');
  const [coverage, setCoverage] = useState(null);
  const [loading, setLoading] = useState(true);

  // Key transit network corridors in Madurai regional network
  const transitHubs = [
    { name: 'Madurai (Periyar / Mattuthavani / Arappalayam)', role: 'Central District Hub', type: 'HUB' },
    { name: 'Usilampatti', role: 'Western Madurai Corridor', type: 'TOWN' },
    { name: 'Thirumangalam', role: 'Southern Madurai Corridor', type: 'TOWN' },
    { name: 'Vadipatti', role: 'Northwestern Highway Corridor', type: 'TOWN' },
    { name: 'Melur', role: 'Northeastern Corridor', type: 'TOWN' },
    { name: 'Sholavandan', role: 'Vaigai River Basin Transit', type: 'TOWN' },
    { name: 'Alanganallur', role: 'Rural Agricultural Belt', type: 'TOWN' },
    { name: 'Palamedu', role: 'Northern Taluk Transit', type: 'TOWN' },
    { name: 'Ezhumalai', role: 'Peraiyur / Sedapatti Link', type: 'HUB' },
    { name: 'Batlagundu', role: 'Regional Highway Connection', type: 'HUB' },
    { name: 'Nilakottai', role: 'Dindigul Border Transit Hub', type: 'HUB' },
    { name: 'Dindigul', role: 'Inter-District Northern Corridor', type: 'HUB' }
  ];

  useEffect(() => {
    async function loadStats() {
      try {
        const stats = await fetchCoverage();
        setCoverage(stats);
      } catch (err) {
        console.warn('Coverage loading note:', err);
      } finally {
        setLoading(false);
      }
    }
    loadStats();
  }, []);

  const filteredLocations = locations.filter((loc) =>
    loc.toLowerCase().includes(filter.toLowerCase())
  );

  return (
    <section className="network-dashboard-section" id="network">
      {/* Section Header */}
      <div className="section-title-wrap">
        <div className="section-badge">DISTRICT COVERAGE & TRANSIT NETWORK</div>
        <h2 className="section-heading">Coverage Dashboard & Schematic Network</h2>
        <p className="section-desc">
          Distinguishing 100% Census location search coverage from verified transit access and network corridors.
        </p>
      </div>

      {/* Two Coverage Category Cards */}
      <div className="coverage-categories-grid">
        {/* Card A: Location Search Coverage */}
        <div className="coverage-panel-card">
          <div className="coverage-panel-header">
            <MapPin size={16} color="var(--color-navy-800)" />
            <span className="panel-title">Location Search Coverage</span>
            <span className="panel-status-tag">100% Searchable</span>
          </div>
          <p className="panel-explanation">
            Every Census location across all 7 Madurai taluks can be queried as an origin or destination.
          </p>

          <div className="stat-cards-row">
            <div className="stat-card">
              <div className="stat-number">{coverage?.total_locations || 610}</div>
              <div className="stat-caption">Total Locations</div>
            </div>
            <div className="stat-card">
              <div className="stat-number highlight-terracotta">{coverage?.villages || 570}</div>
              <div className="stat-caption">Rural Villages</div>
            </div>
            <div className="stat-card">
              <div className="stat-number highlight-navy">{coverage?.towns || 40}</div>
              <div className="stat-caption">Urban Towns</div>
            </div>
          </div>
        </div>

        {/* Card B: Transit Access Coverage */}
        <div className="coverage-panel-card">
          <div className="coverage-panel-header">
            <Bus size={16} color="var(--color-terracotta-600)" />
            <span className="panel-title">Transit Access & Geographic Coverage</span>
            <span className="panel-status-tag">Verified & Anchored</span>
          </div>
          <p className="panel-explanation">
            Physical bus stops mapped from OpenStreetMap and Census coordinates, with AI taluk centroids for gaps.
          </p>

          <div className="stat-cards-row">
            <div className="stat-card">
              <div className="stat-number">{coverage?.locations_with_coordinates || 472}</div>
              <div className="stat-caption">Mapped Coords</div>
            </div>
            <div className="stat-card">
              <div className="stat-number highlight-green">
                {(coverage?.locations_with_direct_access || 0) + (coverage?.locations_with_nearby_access || 0) || 186}
              </div>
              <div className="stat-caption">Nearby / Direct Stop</div>
            </div>
            <div className="stat-card">
              <div className="stat-number highlight-muted">
                {coverage?.unresolved_locations || 138}
              </div>
              <div className="stat-caption">Centroid Anchored</div>
            </div>
          </div>
        </div>
      </div>

      {/* Schematic Transit Network Corridors */}
      <div className="transit-network-panel">
        <div className="transit-network-header-bar">
          <div className="network-header-left">
            <Network size={16} color="var(--color-navy-800)" />
            <span className="network-title">Madurai Regional Transit Hubs & Corridors</span>
          </div>
          <div className="network-stats-pills">
            <span className="net-pill">30 Transit Hubs</span>
            <span className="net-pill">55 Directed Edges</span>
            <span className="net-pill">26 Route Records</span>
          </div>
        </div>

        {/* Connected Hubs Chips */}
        <div className="network-hubs-grid">
          {transitHubs.map((hub) => (
            <div
              key={hub.name}
              className="hub-chip"
              onClick={() => onSelectStop && onSelectStop(hub.name.split(' (')[0])}
              role="button"
              tabIndex={0}
              title={`Click to use ${hub.name} in journey planner`}
            >
              <div className="hub-dot" />
              <div className="hub-info">
                <span className="hub-name">{hub.name}</span>
                <span className="hub-role">{hub.role}</span>
              </div>
            </div>
          ))}
        </div>

        {/* Searchable Census Locations Browser */}
        <div className="locations-browser-bar">
          <div className="browser-header">
            <span>Filter All 610 Census Villages & Towns:</span>
            <div className="browser-input-wrap">
              <Search size={14} />
              <input
                type="text"
                placeholder="Search village name..."
                value={filter}
                onChange={(e) => setFilter(e.target.value)}
                className="browser-input"
              />
            </div>
          </div>

          <div className="browser-pills-scroll">
            {filteredLocations.slice(0, 48).map((loc) => (
              <button
                key={loc}
                type="button"
                className="browser-loc-tag"
                onClick={() => onSelectStop && onSelectStop(loc)}
              >
                <MapPin size={10} />
                <span>{loc}</span>
              </button>
            ))}
            {filteredLocations.length > 48 && (
              <span className="browser-more-note">
                + {filteredLocations.length - 48} more searchable in planner
              </span>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
