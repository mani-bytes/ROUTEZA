import React, { useState, useEffect } from 'react';
import {
  X,
  CheckCircle2,
  Clock,
  IndianRupee,
  Activity,
  Users,
  AlertCircle,
  Sparkles,
  Send,
} from 'lucide-react';
import { submitTripFeedback, fetchFeedbackStats } from '../services/api';

export default function TripFeedbackModal({
  isOpen,
  onClose,
  origin,
  destination,
  route,
  departureTime = '08:00',
  onSubmitted,
}) {
  const [farePaid, setFarePaid] = useState('');
  const [waitingTime, setWaitingTime] = useState('');
  const [actualTravelTime, setActualTravelTime] = useState('');
  const [status, setStatus] = useState('on_time');
  const [crowding, setCrowding] = useState('medium');
  const [notes, setNotes] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);
  const [stats, setStats] = useState(null);

  useEffect(() => {
    if (!isOpen) return;
    setError(null);
    setResult(null);
    setFarePaid(route?.fare ? String(Math.round(route.fare)) : '');
    setWaitingTime(route?.waiting_time_min != null ? String(Math.round(route.waiting_time_min)) : '');
    setActualTravelTime(route?.travel_time_min != null ? String(Math.round(route.travel_time_min)) : '');
    setStatus('on_time');
    setCrowding('medium');
    setNotes('');

    fetchFeedbackStats(origin, destination)
      .then((data) => setStats(data))
      .catch(() => setStats(null));
  }, [isOpen, origin, destination, route]);

  if (!isOpen) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!farePaid && !waitingTime && !actualTravelTime) {
      setError('Please enter at least one observation (fare, waiting time, or travel time).');
      return;
    }

    setIsSubmitting(true);
    setError(null);

    try {
      const payload = {
        origin,
        destination,
        fare_paid_inr: farePaid !== '' ? Number(farePaid) : null,
        waiting_time_min: waitingTime !== '' ? Number(waitingTime) : null,
        actual_travel_time_min: actualTravelTime !== '' ? Number(actualTravelTime) : null,
        expected_travel_time_min: route?.travel_time_min != null ? Number(route.travel_time_min) : null,
        transfers: route?.transfers ?? 0,
        distance_km: route?.in_vehicle_distance_km ?? null,
        stop_count: Math.max(2, route?.path?.length || 2),
        departure_time: departureTime || '08:00',
        status,
        crowding,
        notes: notes.trim() || null,
      };

      const res = await submitTripFeedback(payload);
      setResult(res);
      setStats({
        total_reports: (stats?.total_reports || 0) + 1,
        corridor_stats: res.corridor_stats,
        calibration_status: res.calibration_status,
      });
      if (onSubmitted) {
        onSubmitted(res);
      }
    } catch (err) {
      setError(err.message || 'Unable to save trip report right now.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const cal = result?.calibration_status || stats?.calibration_status;
  const corridor = result?.corridor_stats || stats?.corridor_stats;
  const isSelfLearning = cal?.model_mode === 'SELF_LEARNING_RECALIBRATED';

  return (
    <div
      className="rtz-modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby="trip-feedback-modal-title"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="rtz-modal-card">
        {/* Header */}
        <div className="rtz-modal-header">
          <div>
            <div className="rtz-modal-eyebrow">
              <Users size={13} />
              <span>Crowdsourced Transit Intelligence</span>
            </div>
            <h2 id="trip-feedback-modal-title" className="rtz-modal-title">
              Report Actual Trip
            </h2>
            <p className="rtz-modal-subtitle">
              {origin} → {destination}
            </p>
          </div>
          <button
            type="button"
            className="rtz-modal-close"
            onClick={onClose}
            aria-label="Close trip feedback modal"
          >
            <X size={18} />
          </button>
        </div>

        {/* Live Model Status Ribbon */}
        <div className={`rtz-calibration-ribbon ${isSelfLearning ? 'mode-learning' : 'mode-prior'}`}>
          <div className="rtz-calibration-left">
            {isSelfLearning ? <Sparkles size={14} /> : <Activity size={14} />}
            <span>
              <strong>
                {isSelfLearning ? 'Self-Learning Model Active' : 'Prior-Calibrated Model'}
              </strong>
              {' · '}
              {corridor?.report_count || 0} report{(corridor?.report_count || 0) === 1 ? '' : 's'} on this corridor
            </span>
          </div>
          <span className="rtz-calibration-chip">
            {isSelfLearning
              ? `MAE: ${cal?.mae_min ?? '—'}m (${cal?.training_samples} trips)`
              : `${cal?.training_samples || 0}/3 trips to recalibrate`}
          </span>
        </div>

        {/* Success Confirmation View */}
        {result ? (
          <div className="rtz-modal-body">
            <div className="rtz-feedback-success-box">
              <CheckCircle2 size={28} color="#059669" />
              <h3>Report Saved & Route Metrics Updated</h3>
              <p>{result.message}</p>

              <div className="rtz-feedback-stats-grid">
                <div className="rtz-fb-stat-tile">
                  <span className="rtz-fb-stat-val">
                    {corridor?.median_fare_inr != null ? `₹${Math.round(corridor.median_fare_inr)}` : '—'}
                  </span>
                  <span className="rtz-fb-stat-lbl">Community Median Fare</span>
                </div>
                <div className="rtz-fb-stat-tile">
                  <span className="rtz-fb-stat-val">
                    {corridor?.avg_waiting_time_min != null ? `${Math.round(corridor.avg_waiting_time_min)}m` : '—'}
                  </span>
                  <span className="rtz-fb-stat-lbl">Avg. Waiting Time</span>
                </div>
                <div className="rtz-fb-stat-tile">
                  <span className="rtz-fb-stat-val">
                    {corridor?.on_time_rate != null ? `${Math.round(corridor.on_time_rate * 100)}%` : '—'}
                  </span>
                  <span className="rtz-fb-stat-lbl">Observed On-Time</span>
                </div>
              </div>

              <div className="rtz-fb-model-note">
                Model mode: <strong>{result.calibration_status.model_mode}</strong>
                {result.calibration_status.mae_min != null && (
                  <> · Delay MAE: <strong>{result.calibration_status.mae_min} min</strong></>
                )}
                {' · '}Total logged trips: <strong>{result.calibration_status.training_samples}</strong>
              </div>

              <button
                type="button"
                className="btn-find-routes"
                style={{ width: '100%', justifyContent: 'center', marginTop: '1rem' }}
                onClick={onClose}
              >
                Done & View Updated Route
              </button>
            </div>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="rtz-modal-body">
            {error && (
              <div className="rtz-modal-error">
                <AlertCircle size={15} />
                <span>{error}</span>
              </div>
            )}

            <div className="rtz-modal-grid-3">
              <div className="param-field">
                <label className="param-label" htmlFor="fb-fare">
                  <IndianRupee size={13} />
                  <span>Actual Fare (₹)</span>
                </label>
                <input
                  id="fb-fare"
                  type="number"
                  min="1"
                  max="2000"
                  step="1"
                  className="param-input"
                  placeholder="e.g. 25"
                  value={farePaid}
                  onChange={(e) => setFarePaid(e.target.value)}
                />
              </div>

              <div className="param-field">
                <label className="param-label" htmlFor="fb-wait">
                  <Clock size={13} />
                  <span>Wait Time (min)</span>
                </label>
                <input
                  id="fb-wait"
                  type="number"
                  min="0"
                  max="240"
                  step="1"
                  className="param-input"
                  placeholder="e.g. 10"
                  value={waitingTime}
                  onChange={(e) => setWaitingTime(e.target.value)}
                />
              </div>

              <div className="param-field">
                <label className="param-label" htmlFor="fb-time">
                  <Activity size={13} />
                  <span>Travel Time (min)</span>
                </label>
                <input
                  id="fb-time"
                  type="number"
                  min="1"
                  max="720"
                  step="1"
                  className="param-input"
                  placeholder={route?.travel_time_min ? `Est. ${Math.round(route.travel_time_min)}` : 'e.g. 42'}
                  value={actualTravelTime}
                  onChange={(e) => setActualTravelTime(e.target.value)}
                />
              </div>
            </div>

            <div className="rtz-modal-grid-2">
              <div className="param-field">
                <label className="param-label">Arrival Punctuality</label>
                <div className="rtz-pill-row">
                  {[
                    { id: 'on_time', label: 'On Time' },
                    { id: 'delayed', label: 'Delayed' },
                    { id: 'very_delayed', label: 'Very Late' },
                  ].map((opt) => (
                    <button
                      key={opt.id}
                      type="button"
                      className={`rtz-choice-pill ${status === opt.id ? `selected-${opt.id}` : ''}`}
                      onClick={() => setStatus(opt.id)}
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>
              </div>

              <div className="param-field">
                <label className="param-label">Bus Crowding</label>
                <div className="rtz-pill-row">
                  {[
                    { id: 'low', label: 'Low' },
                    { id: 'medium', label: 'Medium' },
                    { id: 'high', label: 'High' },
                  ].map((opt) => (
                    <button
                      key={opt.id}
                      type="button"
                      className={`rtz-choice-pill ${crowding === opt.id ? 'selected-neutral' : ''}`}
                      onClick={() => setCrowding(opt.id)}
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            <div className="param-field">
              <label className="param-label" htmlFor="fb-notes">Notes (optional)</label>
              <input
                id="fb-notes"
                type="text"
                maxLength={240}
                className="param-input"
                placeholder="e.g. Express bus departed promptly from Periyar stand"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
              />
            </div>

            <p className="rtz-modal-disclaimer">
              Your report helps replace unverified rural estimates with transparent Community-Verified
              fares, waiting times, and self-learning delay reliability scores.
            </p>

            <div className="rtz-modal-actions">
              <button
                type="button"
                className="btn-modal-secondary"
                onClick={onClose}
                disabled={isSubmitting}
              >
                Cancel
              </button>
              <button
                type="submit"
                className="btn-find-routes"
                disabled={isSubmitting}
              >
                {isSubmitting ? (
                  <>
                    <div className="routeza-spinner-sm" />
                    <span>Saving...</span>
                  </>
                ) : (
                  <>
                    <Send size={14} />
                    <span>Submit & Recalibrate</span>
                  </>
                )}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}
