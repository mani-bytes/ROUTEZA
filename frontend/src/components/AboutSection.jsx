import React from 'react';
import { Info, Code, Layers, ShieldCheck, CheckCircle2 } from 'lucide-react';

export default function AboutSection() {
  const criteriaList = [
    { title: 'Travel Time', desc: 'In-vehicle duration and transfer delays' },
    { title: 'Fare', desc: 'Verified operator fare or transparent unverified status' },
    { title: 'Waiting Time', desc: 'Departure headway or transparent undefined status' },
    { title: 'Transfers', desc: 'Number of bus/corridor vehicle switches' },
    { title: 'Access Distance', desc: 'Straight-line distance from village to transit stop' }
  ];

  const techStack = [
    'React 18',
    'FastAPI',
    'Python 3.14',
    'NetworkX Graph Engine',
    'Machine Learning Multi-Criteria Ranking',
    'OpenStreetMap Transit Stops',
    'Gemini AI Route Engine'
  ];

  return (
    <section className="about-project-section" id="about">
      <div className="section-title-wrap">
        <div className="section-badge">RESEARCH & METHODOLOGY</div>
        <h2 className="section-heading">About the Project</h2>
        <p className="project-official-title">
          "Machine Learning-Based Multi-Criteria Public Transit Route Recommendation System for Rural and Semi-Urban Tamil Nadu"
        </p>
      </div>

      <div className="about-grid-columns">
        {/* Left Column: Scope & Methodology */}
        <div className="about-info-panel">
          <div className="about-panel-title">
            <Info size={16} color="var(--color-navy-800)" />
            <span>Problem Formulation & Scope</span>
          </div>
          <p className="about-text-content">
            Rural commuters across Madurai district often face fragmented bus services and lack digitized transit information. This system addresses transit gaps across 610 Census locations by combining verified local transit corridors with AI-assisted route calculation to ensure no village is left without a practical route recommendation.
          </p>

          <div className="about-tech-stack-wrap">
            <span className="tech-stack-label">Technology Architecture:</span>
            <div className="tech-pills-row">
              {techStack.map((tech) => (
                <span key={tech} className="tech-pill">
                  {tech}
                </span>
              ))}
            </div>
          </div>
        </div>

        {/* Right Column: Multi-Criteria Framework */}
        <div className="about-info-panel">
          <div className="about-panel-title">
            <Layers size={16} color="var(--color-terracotta-600)" />
            <span>Multi-Criteria Evaluation Criteria</span>
          </div>
          <p className="about-text-content">
            Routes are evaluated and ranked based on 5 commuter criteria without introducing subjective or unmeasured reliability claims:
          </p>

          <div className="criteria-cards-list">
            {criteriaList.map((crit) => (
              <div key={crit.title} className="criteria-row-item">
                <span className="crit-check">✓</span>
                <div>
                  <strong className="crit-title">{crit.title}</strong>
                  <span className="crit-desc"> — {crit.desc}</span>
                </div>
              </div>
            ))}
          </div>

          <div className="data-integrity-box">
            <ShieldCheck size={16} color="var(--color-navy-800)" />
            <div>
              <strong>Strict Academic Data Integrity:</strong>
              <p>
                Validated data and AI-calculated estimates are clearly separated. The system never invents official TNSTC bus numbers, published departure timetables, or exact fares.
              </p>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
