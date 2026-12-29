import React from 'react';
import { Compass, CheckCircle2, Navigation, Layers, ShieldCheck, ArrowRight } from 'lucide-react';
import { Link } from 'react-router-dom';
import RoutezaLogo from '../components/RoutezaLogo';

export default function AboutPage() {
  const pipelineSteps = [
    { title: 'Locations', desc: '610 Census villages & municipal towns indexed' },
    { title: 'Transit Network', desc: 'Validated bus corridors & transit transfer hubs' },
    { title: 'Candidate Routes', desc: 'Direct edges & AI-assisted multi-hop routes' },
    { title: 'Multi-Criteria Evaluation', desc: '5 commuter criteria weighted numerically' },
    { title: 'Personalized Recommendation', desc: 'Ranked journeys matching your exact preference' }
  ];

  const criteriaCards = [
    { name: 'Travel Time', desc: 'Calculates vehicle journey speed and connection delays' },
    { name: 'Fare', desc: 'Evaluates verified operator fares where available' },
    { name: 'Waiting Time', desc: 'Considers departure schedules and connection headways' },
    { name: 'Transfers', desc: 'Prioritizes direct corridors to minimize vehicle switches' },
    { name: 'Walking Distance', desc: 'Measures straight-line access to nearest transit stops' }
  ];

  return (
    <div className="routeza-about-page">
      <div className="content-container">
        {/* Startup Mission Banner */}
        <div className="about-hero-section text-center">
          <div className="about-badge-tag">ABOUT ROUTEZA</div>
          <h1 className="about-main-title">Travel smarter with ROUTEZA.</h1>
          <p className="about-main-lead">
            ROUTEZA helps commuters across rural and semi-urban Tamil Nadu discover practical public transportation journeys
            by evaluating routes across travel time, fare, waiting time, transfers, and walking distance.
          </p>
        </div>

        {/* Visual Pipeline: How ROUTEZA Works */}
        <div className="about-pipeline-card">
          <h2 className="pipeline-heading">How ROUTEZA works</h2>
          <p className="pipeline-subheading">
            Our routing engine bridges data gaps using geographic intelligence and multi-criteria mathematical ranking.
          </p>

          <div className="pipeline-flow-diagram">
            {pipelineSteps.map((step, idx) => (
              <React.Fragment key={step.title}>
                <div className="pipeline-step-node">
                  <div className="pipeline-step-number">{idx + 1}</div>
                  <strong className="pipeline-step-title">{step.title}</strong>
                  <span className="pipeline-step-desc">{step.desc}</span>
                </div>
                {idx < pipelineSteps.length - 1 && (
                  <div className="pipeline-step-arrow" aria-hidden="true">
                    <ArrowRight size={18} />
                  </div>
                )}
              </React.Fragment>
            ))}
          </div>
        </div>

        {/* 5 Commuter Evaluation Criteria */}
        <div className="about-criteria-section">
          <h2 className="criteria-section-title">Multi-Criteria Optimization</h2>
          <p className="criteria-section-desc">
            Unlike simple single-metric navigation tools, ROUTEZA balances multiple real-world factors without subjective or unmeasured claims.
          </p>

          <div className="criteria-cards-grid">
            {criteriaCards.map((crit) => (
              <div key={crit.name} className="criteria-card-item">
                <div className="crit-icon-circle">
                  <CheckCircle2 size={16} color="var(--color-mint)" />
                </div>
                <div className="crit-text-block">
                  <strong className="crit-name">{crit.name}</strong>
                  <p className="crit-desc">{crit.desc}</p>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Startup Data Transparency */}
        <div className="about-integrity-panel">
          <div className="integrity-panel-header">
            <ShieldCheck size={20} color="var(--color-secondary-teal)" />
            <h3>Data Integrity & Truthful Estimates</h3>
          </div>
          <p>
            When verified timetable schedules or fares are not officially published, ROUTEZA displays them as transparent unverified values rather than fabricating hypothetical GPS or timetable feeds. If a direct verified route is absent, our AI route calculation constructs a practical journey estimate using verified geography and corridor speeds.
          </p>
          <div className="about-cta-row">
            <Link to="/app" className="btn-primary-auth btn-about-cta">
              <span>Start Planning with ROUTEZA</span>
              <ArrowRight size={16} />
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
