import React, { useState, useEffect } from 'react';
import { MapPin, ArrowLeftRight, Clock, Calendar, Bus, Sparkles, Navigation } from 'lucide-react';
import LocationAutocomplete from './LocationAutocomplete';

export default function SearchPanel({
  fromLoc,
  setFromLoc,
  toLoc,
  setToLoc,
  date,
  setDate,
  time,
  setTime,
  preference,
  setPreference,
  preferences = ['Fastest', 'Cheapest', 'Least Waiting', 'Fewest Transfers', 'Balanced'],
  onSearch,
  isLoading
}) {
  const [loadingStep, setLoadingStep] = useState(0);

  // Progressive loading steps during journey calculation
  useEffect(() => {
    let interval;
    if (isLoading) {
      setLoadingStep(0);
      interval = setInterval(() => {
        setLoadingStep((prev) => (prev < 3 ? prev + 1 : prev));
      }, 350);
    } else {
      setLoadingStep(0);
    }
    return () => clearInterval(interval);
  }, [isLoading]);

  const handleSwap = () => {
    const temp = fromLoc;
    setFromLoc(toLoc);
    setToLoc(temp);
  };

  const handleShortcut = (from, to, pref = 'Fastest') => {
    setFromLoc(from);
    setToLoc(to);
    setPreference(pref);
    if (onSearch) {
      setTimeout(() => onSearch(from, to, date, time, pref), 50);
    }
  };

  const preferenceConfig = [
    { key: 'Fastest', label: 'Fastest', icon: '⏱' },
    { key: 'Cheapest', label: 'Cheapest', icon: '₹' },
    { key: 'Least Waiting', label: 'Least Waiting', icon: '⌛' },
    { key: 'Fewest Transfers', label: 'Fewest Transfers', icon: '⇄' },
    { key: 'Balanced', label: 'Balanced', icon: '⚖' }
  ];

  const loadingStepsText = [
    '1. Resolving location coordinates...',
    '2. Checking local transit graph...',
    '3. Calculating candidate journeys...',
    '4. Performing multi-criteria ranking...'
  ];

  return (
    <div className="planner-card" id="planner">
      {/* Planner Card Top Header */}
      <div className="planner-header">
        <div className="planner-title-group">
          <span className="planner-badge">JOURNEY PLANNER</span>
          <span className="planner-subtitle">610 Census Locations • Validated Network & AI Routing</span>
        </div>
        <div className="planner-meta">
          <span>Madurai District, TN</span>
        </div>
      </div>

      <form
        className="planner-form"
        onSubmit={(e) => {
          e.preventDefault();
          if (onSearch) onSearch();
        }}
      >
        {/* Origin / Destination Row */}
        <div className="planner-od-row">
          <div className="planner-od-col">
            <LocationAutocomplete
              id="planner-from-input"
              label="Starting Location (Origin)"
              value={fromLoc}
              onChange={setFromLoc}
              placeholder="Search village or town (e.g. Vadipatti, Kidaripatti)..."
              icon={MapPin}
              iconColor="var(--color-navy-800)"
              required={true}
            />
          </div>

          <div className="planner-swap-container">
            <button
              type="button"
              className="planner-swap-btn"
              onClick={handleSwap}
              title="Swap Origin and Destination"
              aria-label="Swap Locations"
            >
              <ArrowLeftRight size={16} />
            </button>
          </div>

          <div className="planner-od-col">
            <LocationAutocomplete
              id="planner-to-input"
              label="Destination Location"
              value={toLoc}
              onChange={setToLoc}
              placeholder="Search village or town (e.g. Poolampatti, Usilampatti)..."
              icon={MapPin}
              iconColor="var(--color-terracotta-600)"
              required={true}
            />
          </div>
        </div>

        {/* Controls Row: Date, Time, Preference Segmented Control, Find Route */}
        <div className="planner-controls-row">
          <div className="planner-param-col planner-date-col">
            <label className="input-label" htmlFor="planner-date">
              <Calendar size={13} />
              Travel Date
            </label>
            <input
              id="planner-date"
              type="date"
              className="custom-input planner-input"
              value={date}
              onChange={(e) => setDate(e.target.value)}
              required
            />
          </div>

          <div className="planner-param-col planner-time-col">
            <label className="input-label" htmlFor="planner-time">
              <Clock size={13} />
              Departure Time
            </label>
            <input
              id="planner-time"
              type="time"
              className="custom-input planner-input"
              value={time}
              onChange={(e) => setTime(e.target.value)}
              required
            />
          </div>

          <div className="planner-param-col planner-pref-col">
            <label className="input-label">
              <span>Preference</span>
              <span className="pref-sublabel">(Multi-criteria weighting)</span>
            </label>
            <div className="segmented-preference-control" role="radiogroup" aria-label="Route Optimization Preference">
              {preferenceConfig.map((item) => {
                const isSelected = preference === item.key;
                return (
                  <button
                    key={item.key}
                    type="button"
                    role="radio"
                    aria-checked={isSelected}
                    className={`segment-btn ${isSelected ? 'segment-active' : ''}`}
                    onClick={() => setPreference(item.key)}
                  >
                    <span className="segment-icon">{item.icon}</span>
                    <span className="segment-text">{item.label}</span>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="planner-param-col planner-submit-col">
            <button
              type="submit"
              className="planner-find-btn"
              disabled={isLoading || !fromLoc || !toLoc}
            >
              {isLoading ? (
                <>
                  <div className="spinner" />
                  <span>Finding journey...</span>
                </>
              ) : (
                <>
                  <Bus size={17} />
                  <span>FIND ROUTE</span>
                </>
              )}
            </button>
          </div>
        </div>

        {/* Progressive Loading Status Indicator */}
        {isLoading && (
          <div className="planner-loading-progression">
            <div className="loading-step-text">
              <span className="pulse-dot" />
              {loadingStepsText[loadingStep]}
            </div>
          </div>
        )}

        {/* Compact Sample Journey Shortcuts */}
        <div className="planner-shortcuts-bar">
          <span className="shortcuts-label">Sample Journeys:</span>
          <div className="shortcuts-pills">
            <button
              type="button"
              className="shortcut-chip ai-chip"
              onClick={() => handleShortcut('Vadipatti (TP)', 'Poolampatti', 'Fastest')}
            >
              <Sparkles size={11} />
              Vadipatti (TP) → Poolampatti
              <span className="chip-tag">AI-Calculated</span>
            </button>
            <button
              type="button"
              className="shortcut-chip"
              onClick={() => handleShortcut('Kidaripatti', 'Usilampatti (M)', 'Fastest')}
            >
              Kidaripatti → Usilampatti (M)
              <span className="chip-tag">Village to Town</span>
            </button>
            <button
              type="button"
              className="shortcut-chip"
              onClick={() => handleShortcut('Madurai', 'Usilampatti', 'Fastest')}
            >
              Madurai → Usilampatti
              <span className="chip-tag">Validated</span>
            </button>
            <button
              type="button"
              className="shortcut-chip"
              onClick={() => handleShortcut('Madurai', 'Thirumangalam', 'Balanced')}
            >
              Madurai → Thirumangalam
              <span className="chip-tag">1 Transfer</span>
            </button>
          </div>
        </div>
      </form>
    </div>
  );
}
