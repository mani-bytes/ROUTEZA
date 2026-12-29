import React, { useState, useEffect, useRef } from 'react';
import { MapPin, Search, X, Loader2 } from 'lucide-react';
import { searchLocations } from '../services/api';

export default function LocationAutocomplete({
  id,
  label,
  value,
  onChange,
  placeholder = 'Search location...',
  icon: IconComponent = MapPin,
  iconColor = 'var(--color-secondary-teal)',
  required = false
}) {
  const [query, setQuery] = useState(value || '');
  const [results, setResults] = useState([]);
  const [isOpen, setIsOpen] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const containerRef = useRef(null);

  // Sync internal input when parent value changes externally
  useEffect(() => {
    setQuery(value || '');
  }, [value]);

  // Handle outside click to close dropdown
  useEffect(() => {
    function handleClickOutside(event) {
      if (containerRef.current && !containerRef.current.contains(event.target)) {
        setIsOpen(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Fetch results when query changes or on focus
  useEffect(() => {
    if (!isOpen) return;

    let isMounted = true;
    const timer = setTimeout(async () => {
      setIsLoading(true);
      try {
        const res = await searchLocations(query.trim(), 20);
        if (isMounted) {
          setResults(res.results || []);
        }
      } catch (err) {
        console.warn('Search error:', err);
      } finally {
        if (isMounted) setIsLoading(false);
      }
    }, 180);

    return () => {
      isMounted = false;
      clearTimeout(timer);
    };
  }, [query, isOpen]);

  const handleSelect = (loc) => {
    setQuery(loc.location_name);
    onChange(loc.location_name);
    setIsOpen(false);
  };

  const handleClear = () => {
    setQuery('');
    onChange('');
    setIsOpen(true);
  };

  return (
    <div className="routeza-input-group" ref={containerRef} style={{ position: 'relative' }}>
      {label && (
        <label className="routeza-field-label" htmlFor={id}>
          <IconComponent size={13} color={iconColor} />
          <span>{label}</span>
        </label>
      )}

      <div className="routeza-input-wrapper">
        <input
          id={id}
          type="text"
          className="routeza-text-input"
          placeholder={placeholder}
          value={query}
          autoComplete="off"
          required={required}
          onChange={(e) => {
            setQuery(e.target.value);
            setIsOpen(true);
          }}
          onFocus={() => setIsOpen(true)}
        />

        <div className="routeza-input-actions">
          {isLoading && <Loader2 size={14} className="routeza-spinner-sm" />}
          {!isLoading && query && (
            <button
              type="button"
              className="routeza-clear-btn"
              onClick={handleClear}
              title="Clear input"
            >
              <X size={13} />
            </button>
          )}
        </div>
      </div>

      {isOpen && (
        <div className="routeza-dropdown-menu">
          <div className="dropdown-menu-header">
            <span>Locations ({results.length} found)</span>
            <span className="dropdown-sub-counter">District Coverage</span>
          </div>

          <div className="dropdown-results-scroll">
            {results.length === 0 && !isLoading && (
              <div className="dropdown-empty-notice">
                No matching location found.
              </div>
            )}

            {results.map((loc) => {
              const isSelected = loc.location_name.toLowerCase() === value?.toLowerCase();
              const isVillage = loc.location_type === 'VILLAGE';

              return (
                <div
                  key={`${loc.location_id}-${loc.location_name}`}
                  className={`dropdown-result-row ${isSelected ? 'row-selected' : ''}`}
                  onClick={() => handleSelect(loc)}
                >
                  <div className="result-row-primary">
                    <div className="result-name-group">
                      <strong>{loc.location_name}</strong>
                      <span className={`location-type-tag ${isVillage ? 'tag-village' : 'tag-town'}`}>
                        {isVillage ? 'Village' : 'Town'}
                      </span>
                    </div>

                    {loc.access_distance_km !== null && loc.access_distance_km !== undefined && (
                      <span className="result-access-distance">
                        ~{loc.access_distance_km} km access
                      </span>
                    )}
                  </div>

                  <div className="result-row-secondary">
                    <span>District Transit Area</span>
                    {loc.subdistrict_code && (
                      <>
                        <span>•</span>
                        <span>Taluk #{loc.subdistrict_code}</span>
                      </>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
