import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Bookmark, ArrowRight, Trash2, Compass, Clock, MapPin } from 'lucide-react';
import { useSavedJourneys } from '../context/SavedJourneysContext';

export default function SavedPage() {
  const { savedJourneys, removeJourney } = useSavedJourneys();
  const navigate = useNavigate();

  const handlePlanAgain = (journey) => {
    // Navigate to /app and pass selected journey parameters
    navigate('/app', {
      state: {
        from: journey.from,
        to: journey.to,
        preference: journey.preference || 'Fastest'
      }
    });
  };

  return (
    <div className="routeza-saved-page">
      <div className="content-container">
        {/* Page Header */}
        <div className="saved-page-header">
          <div className="saved-header-left">
            <h1 className="saved-page-title">Saved journeys</h1>
            <p className="saved-page-subtitle">
              Quick access to your regular commute, college routes, and favorite corridors.
            </p>
          </div>
          <div className="saved-counter-badge-large">
            {savedJourneys.length} Saved
          </div>
        </div>

        {/* Empty state if no journeys saved */}
        {savedJourneys.length === 0 ? (
          <div className="saved-empty-card text-center">
            <div className="empty-bookmark-circle">
              <Bookmark size={32} color="var(--color-secondary-teal)" />
            </div>
            <h3 className="empty-title">No saved journeys yet</h3>
            <p className="empty-subtitle">
              When you search for routes, click the bookmark icon to save them for quick 1-click access.
            </p>
            <button
              type="button"
              className="btn-plan-first"
              onClick={() => navigate('/app')}
            >
              <Compass size={16} />
              <span>Plan your first journey</span>
            </button>
          </div>
        ) : (
          <div className="saved-journeys-grid">
            {savedJourneys.map((journey) => (
              <div key={journey.id} className="saved-journey-card">
                <div className="saved-card-top">
                  <div className="saved-title-row">
                    <span className="saved-label-tag">{journey.title || 'Saved Journey'}</span>
                    <span className="saved-pref-tag">{journey.preference || 'Fastest'}</span>
                  </div>

                  <button
                    type="button"
                    className="btn-remove-saved"
                    onClick={() => removeJourney(journey.id)}
                    title="Remove saved journey"
                    aria-label={`Remove saved journey ${journey.from} to ${journey.to}`}
                  >
                    <Trash2 size={15} />
                  </button>
                </div>

                <div className="saved-od-flow">
                  <div className="od-point">
                    <span className="od-point-dot origin-dot" />
                    <span className="od-point-name">{journey.from}</span>
                  </div>
                  <div className="od-connector-line" />
                  <div className="od-point">
                    <span className="od-point-dot dest-dot" />
                    <span className="od-point-name">{journey.to}</span>
                  </div>
                </div>

                <div className="saved-card-actions">
                  <span className="saved-timestamp">{journey.savedAt || 'Saved'}</span>
                  <button
                    type="button"
                    className="btn-plan-again"
                    onClick={() => handlePlanAgain(journey)}
                  >
                    <span>Plan again</span>
                    <ArrowRight size={14} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
