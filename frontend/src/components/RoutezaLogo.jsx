import React from 'react';

export default function RoutezaLogo({
  size = 'default', // 'small', 'default', 'large'
  showTagline = false,
  inverted = false
}) {
  const isLarge = size === 'large';
  const isSmall = size === 'small';

  const logoColor = inverted ? '#FFFFFF' : 'var(--color-primary-teal)';
  const glyphMint = 'var(--color-mint)';
  const glyphCoral = 'var(--color-coral)';

  return (
    <div className={`routeza-brand-block ${isLarge ? 'logo-large' : isSmall ? 'logo-small' : ''}`}>
      <div className="routeza-logo-row">
        {/* Modern Route Glyph */}
        <div className="routeza-glyph" aria-hidden="true">
          <svg
            width={isLarge ? "32" : isSmall ? "20" : "26"}
            height={isLarge ? "32" : isSmall ? "20" : "26"}
            viewBox="0 0 28 28"
            fill="none"
          >
            {/* Background pill */}
            <rect width="28" height="28" rx="7" fill={inverted ? 'rgba(255,255,255,0.15)' : 'var(--color-primary-teal)'} />
            {/* Route track */}
            <path
              d="M7 20L14 8L21 16"
              stroke={glyphMint}
              strokeWidth="2.75"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
            {/* Node pins */}
            <circle cx="7" cy="20" r="2.2" fill="#FFFFFF" />
            <circle cx="14" cy="8" r="2.5" fill={glyphCoral} />
            <circle cx="21" cy="16" r="2.2" fill="#FFFFFF" />
          </svg>
        </div>

        {/* Wordmark */}
        <span
          className="routeza-wordmark"
          style={{ color: logoColor }}
        >
          ROUTEZA
        </span>
      </div>

      {showTagline && (
        <span
          className="routeza-tagline"
          style={{ color: inverted ? 'rgba(255,255,255,0.75)' : 'var(--color-text-secondary)' }}
        >
          Smart journeys. Better routes.
        </span>
      )}
    </div>
  );
}
