import React, { useState, useEffect, useRef } from 'react';
import { useLocation, Link, useNavigate } from 'react-router-dom';
import {
  Camera,
  Upload,
  Languages,
  CheckCircle2,
  AlertTriangle,
  Info,
  ArrowRight,
  Sparkles,
  MapPin,
  RefreshCw,
  Compass,
  Bus,
  Edit3,
  ShieldAlert,
  ChevronRight,
  Eye,
  HelpCircle,
  FileText,
  Volume2,
  VolumeX,
  RotateCw
} from 'lucide-react';
import {
  uploadSignboardOcr,
  translateSignboard,
  matchSignboard,
  fetchSignboardSamples,
  fetchSupportedLanguages
} from '../services/api';

export default function SignboardPage() {
  const location = useLocation();
  const navigate = useNavigate();
  const fileInputRef = useRef(null);

  // Incoming planned journey context (if user arrived from Plan Journey page)
  const plannedDestFromState = location.state?.destination || null;
  const plannedOriginFromState = location.state?.origin || null;
  const plannedRoutePathFromState = location.state?.routePath || [];

  const [plannedDest, setPlannedDest] = useState(plannedDestFromState);
  const [plannedPath, setPlannedPath] = useState(plannedRoutePathFromState);

  // Signboard state
  const [selectedFile, setSelectedFile] = useState(null);
  const [imagePreview, setImagePreview] = useState(null);
  const [isProcessingOcr, setIsProcessingOcr] = useState(false);
  const [ocrError, setOcrError] = useState(null);
  const [ocrResult, setOcrResult] = useState(null);

  // Human-in-the-loop text correction state
  const [editableTamilText, setEditableTamilText] = useState('');
  const [detectedRouteNumbers, setDetectedRouteNumbers] = useState([]);

  // Translation state
  const [targetLang, setTargetLang] = useState('en');
  const [isTranslating, setIsTranslating] = useState(false);
  const [translationResult, setTranslationResult] = useState(null);

  // Destination Match state
  const [isMatching, setIsMatching] = useState(false);
  const [matchResult, setMatchResult] = useState(null);

  // Curated samples
  const [sampleBoards, setSampleBoards] = useState([]);
  const [selectedSampleId, setSelectedSampleId] = useState(null);

  // Camera facing mode: "environment" (rear camera) or "user" (front camera)
  const [cameraFacingMode, setCameraFacingMode] = useState('environment');

  // Text-To-Speech audio state
  const [isSpeaking, setIsSpeaking] = useState(false);

  // Supported languages
  const languageOptions = [
    { code: 'en', label: 'English', native: 'English' },
    { code: 'ml', label: 'Malayalam', native: 'മലയാളം' },
    { code: 'te', label: 'Telugu', native: 'తెలుగు' },
    { code: 'kn', label: 'Kannada', native: 'ಕನ್ನಡ' },
    { code: 'hi', label: 'Hindi', native: 'हिन्दी' },
    { code: 'ta', label: 'Tamil', native: 'தமிழ்' },
  ];

  // Load curated sample boards on mount
  useEffect(() => {
    fetchSignboardSamples()
      .then((data) => {
        if (data?.samples) setSampleBoards(data.samples);
      })
      .catch((err) => console.warn('Could not load signboard samples:', err));

    return () => {
      if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  // Text-To-Speech Pronunciation Handler
  const speakDestination = (text, langCode) => {
    if (!('speechSynthesis' in window)) {
      alert('Voice readout is not supported in this browser.');
      return;
    }
    if (isSpeaking) {
      window.speechSynthesis.cancel();
      setIsSpeaking(false);
      return;
    }

    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    const voiceLangMap = {
      en: 'en-IN',
      ta: 'ta-IN',
      ml: 'ml-IN',
      te: 'te-IN',
      kn: 'kn-IN',
      hi: 'hi-IN'
    };
    utterance.lang = voiceLangMap[langCode] || 'en-IN';
    utterance.rate = 0.88; // Deliberate pace for clarity at noisy bus stops

    utterance.onstart = () => setIsSpeaking(true);
    utterance.onend = () => setIsSpeaking(false);
    utterance.onerror = () => setIsSpeaking(false);

    window.speechSynthesis.speak(utterance);
  };

  // Handle image file selection
  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    processImageFile(file);
  };

  const processImageFile = async (file) => {
    if (!file.type.startsWith('image/')) {
      setOcrError('Please select a valid image file (JPEG, PNG, or WEBP).');
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      setOcrError('Image exceeds the maximum allowed file size of 10 MB.');
      return;
    }

    setSelectedFile(file);
    setSelectedSampleId(null);
    setOcrError(null);
    setTranslationResult(null);
    setMatchResult(null);

    // Create preview URL
    const reader = new FileReader();
    reader.onload = () => {
      setImagePreview(reader.result);
    };
    reader.readAsDataURL(file);

    // Trigger OCR upload
    setIsProcessingOcr(true);
    try {
      const data = await uploadSignboardOcr(file);
      setOcrResult(data);
      const text = data.cleaned_text || data.raw_text || '';
      setEditableTamilText(text);
      setDetectedRouteNumbers(data.route_numbers || []);

      if (text) {
        // Automatically translate and match if text was extracted
        runTranslationAndMatch(text, targetLang, data.route_numbers || []);
      }
    } catch (err) {
      setOcrError(err.message || 'Failed to process signboard image.');
    } finally {
      setIsProcessingOcr(false);
    }
  };

  // Load a curated test sample directly
  const handleSelectSample = async (sample) => {
    setSelectedSampleId(sample.sample_id);
    setSelectedFile(null);
    setImagePreview(null);
    setOcrError(null);
    setOcrResult({
      success: true,
      raw_text: sample.tamil_text,
      cleaned_text: sample.tamil_text,
      clarity: 'clear',
      confidence_score: 0.98,
      source: 'CURATED_SAMPLE',
      notice: sample.description,
      route_numbers: [sample.route_number],
    });
    setEditableTamilText(sample.tamil_text);
    setDetectedRouteNumbers([sample.route_number]);

    runTranslationAndMatch(sample.tamil_text, targetLang, [sample.route_number]);
  };

  // Trigger Translation & Match for given Tamil text
  const runTranslationAndMatch = async (
    text = editableTamilText,
    lang = targetLang,
    routeNums = detectedRouteNumbers
  ) => {
    if (!text?.trim()) return;

    setIsTranslating(true);
    setIsMatching(true);

    try {
      // 1. Translation
      const transData = await translateSignboard({
        tamilText: text.trim(),
        targetLang: lang,
        routeNumbers: routeNums,
      });
      setTranslationResult(transData);

      // 2. Network Destination Matching
      const matchData = await matchSignboard({
        tamilText: text.trim(),
        translatedDestination: transData.destination_name || transData.translated_text || '',
        plannedDestination: plannedDest,
        plannedRoutePath: plannedPath,
      });
      setMatchResult(matchData);
    } catch (err) {
      console.error('Translation/Matching error:', err);
    } finally {
      setIsTranslating(false);
      setIsMatching(false);
    }
  };

  // Switch target language
  const handleLanguageChange = (langCode) => {
    setTargetLang(langCode);
    if (editableTamilText.trim()) {
      runTranslationAndMatch(editableTamilText, langCode, detectedRouteNumbers);
    }
  };

  // Manual trigger after user edits the Tamil text
  const handleApplyTextCorrection = () => {
    if (!editableTamilText.trim()) {
      setOcrError('Please enter or verify the Tamil signboard text.');
      return;
    }
    setOcrError(null);
    runTranslationAndMatch(editableTamilText, targetLang, detectedRouteNumbers);
  };

  return (
    <div className="routeza-app-page signboard-page">
      <div className="content-container">
        {/* Planned Journey Correlation Banner */}
        {plannedDest && (
          <div
            style={{
              background: '#ECFDF5',
              border: '1px solid #A7F3D0',
              borderRadius: 'var(--radius-md)',
              padding: '0.85rem 1.25rem',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              flexWrap: 'wrap',
              gap: '0.75rem',
              marginBottom: '1.5rem',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Compass size={18} color="var(--color-primary-teal)" />
              <div>
                <span style={{ fontSize: '11px', fontWeight: '700', textTransform: 'uppercase', color: '#065F46' }}>
                  Comparing with Planned Journey
                </span>
                <div style={{ fontSize: '13px', fontWeight: '800', color: 'var(--color-primary-teal)' }}>
                  {plannedOriginFromState ? `${plannedOriginFromState} → ` : ''}{plannedDest}
                </div>
              </div>
            </div>

            <button
              type="button"
              onClick={() => {
                setPlannedDest(null);
                setPlannedPath([]);
                if (editableTamilText.trim()) {
                  matchSignboard({
                    tamilText: editableTamilText,
                    translatedDestination: translationResult?.destination_name || '',
                    plannedDestination: null,
                    plannedRoutePath: [],
                  }).then(setMatchResult);
                }
              }}
              style={{
                fontSize: '11px',
                color: '#065F46',
                background: 'none',
                border: '1px solid #6EE7B7',
                padding: '4px 10px',
                borderRadius: 'var(--radius-pill)',
                cursor: 'pointer',
                fontWeight: '600',
              }}
            >
              Clear Comparison
            </button>
          </div>
        )}

        {/* Hero Header */}
        <div className="planner-hero-intro text-center" style={{ marginBottom: '1.5rem' }}>
          <span
            style={{
              fontSize: '11px',
              fontWeight: '700',
              textTransform: 'uppercase',
              letterSpacing: '0.08em',
              color: 'var(--color-secondary-teal)',
              background: '#E0F2FE',
              padding: '4px 12px',
              borderRadius: 'var(--radius-pill)',
            }}
          >
            Camera & Multilingual Translation
          </span>
          <h1 className="planner-main-heading" style={{ marginTop: '0.5rem' }}>
            Tamil Signboard OCR & Destination Translation
          </h1>
          <p className="planner-main-subheading" style={{ maxWidth: '650px', margin: '0 auto' }}>
            Capture or upload a Tamil bus destination board to extract the Tamil script, correct any letters,
            translate to Malayalam, English, Telugu, Kannada, or Hindi, and verify against your destination.
          </p>
        </div>

        {/* Input & Scanner Section */}
        <div
          style={{
            background: 'var(--color-bg-card)',
            border: '1px solid var(--color-border)',
            borderRadius: 'var(--radius-lg)',
            boxShadow: 'var(--shadow-card)',
            padding: '1.5rem',
            marginBottom: '1.5rem',
          }}
        >
          {/* Quick Curated Samples Ribbon */}
          <div style={{ marginBottom: '1.25rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '12px', fontWeight: '700', color: 'var(--color-primary-teal)', marginBottom: '0.5rem' }}>
              <Sparkles size={14} color="var(--color-secondary-teal)" />
              <span>Or test instantly with a curated sample signboard:</span>
            </div>

            <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
              {sampleBoards.map((s) => {
                const isSelected = selectedSampleId === s.sample_id;
                return (
                  <button
                    key={s.sample_id}
                    type="button"
                    onClick={() => handleSelectSample(s)}
                    style={{
                      background: isSelected ? 'var(--color-primary-teal)' : '#F0FDF4',
                      color: isSelected ? '#FFFFFF' : 'var(--color-primary-teal)',
                      border: `1px solid ${isSelected ? 'var(--color-primary-teal)' : '#BBF7D0'}`,
                      borderRadius: 'var(--radius-pill)',
                      padding: '5px 12px',
                      fontSize: '12px',
                      fontWeight: '600',
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '5px',
                      transition: 'all 0.15s ease',
                    }}
                  >
                    <span>{s.title}</span>
                    <span style={{ opacity: 0.75, fontSize: '10px' }}>({s.route_number})</span>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Camera Controls & Upload / Capture Box */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem', flexWrap: 'wrap', gap: '0.5rem' }}>
            <span style={{ fontSize: '12px', fontWeight: '700', color: 'var(--color-primary-teal)' }}>
              Scan Bus Signboard
            </span>

            {/* Camera Facing Mode Toggle */}
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                setCameraFacingMode((prev) => (prev === 'environment' ? 'user' : 'environment'));
              }}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '5px',
                background: '#FFFFFF',
                border: '1px solid var(--color-border)',
                borderRadius: 'var(--radius-pill)',
                padding: '3px 10px',
                fontSize: '11px',
                fontWeight: '600',
                color: 'var(--color-dark-text)',
                cursor: 'pointer',
              }}
              title="Toggle between Rear Camera and Front Camera"
            >
              <RotateCw size={12} color="var(--color-secondary-teal)" />
              <span>Camera: {cameraFacingMode === 'environment' ? 'Rear (Signboard)' : 'Front (Selfie)'}</span>
            </button>
          </div>

          <div
            onClick={() => fileInputRef.current?.click()}
            style={{
              border: '2px dashed var(--color-secondary-teal)',
              borderRadius: 'var(--radius-md)',
              background: '#F8FAF9',
              padding: '2rem 1.5rem',
              textAlign: 'center',
              cursor: 'pointer',
              transition: 'background 0.2s ease',
              marginBottom: '1rem',
            }}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept="image/jpeg,image/png,image/webp"
              capture={cameraFacingMode}
              onChange={handleFileChange}
              style={{ display: 'none' }}
            />

            <div style={{ display: 'flex', justifyContent: 'center', gap: '1rem', marginBottom: '0.75rem' }}>
              <div
                style={{
                  width: '48px',
                  height: '48px',
                  borderRadius: '50%',
                  background: 'var(--color-primary-teal)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  color: '#FFFFFF',
                }}
              >
                <Camera size={22} />
              </div>
              <div
                style={{
                  width: '48px',
                  height: '48px',
                  borderRadius: '50%',
                  background: 'var(--color-secondary-teal)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  color: '#FFFFFF',
                }}
              >
                <Upload size={22} />
              </div>
            </div>

            <div style={{ fontWeight: '700', fontSize: '15px', color: 'var(--color-primary-teal)', marginBottom: '4px' }}>
              Take a Photo or Upload Tamil Bus Signboard
            </div>
            <p style={{ fontSize: '12px', color: 'var(--color-text-secondary)', margin: 0 }}>
              Supports clear photos of front bus boards, destination boards, or terminal signs (JPEG, PNG, WEBP up to 10 MB).
            </p>
          </div>

          {/* Error Message */}
          {ocrError && (
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                background: '#FEF2F2',
                border: '1px solid #FECACA',
                borderRadius: 'var(--radius-sm)',
                padding: '0.75rem 1rem',
                fontSize: '12.5px',
                color: '#991B1B',
                marginBottom: '1rem',
              }}
            >
              <AlertTriangle size={16} />
              <span>{ocrError}</span>
            </div>
          )}

          {/* Processing Spinner */}
          {isProcessingOcr && (
            <div style={{ textAlign: 'center', padding: '1.5rem 0' }}>
              <div className="routeza-spinner" style={{ margin: '0 auto 0.75rem' }} />
              <div style={{ fontWeight: '700', color: 'var(--color-primary-teal)', fontSize: '14px' }}>
                Analyzing Signboard with Multimodal Tamil OCR...
              </div>
              <div style={{ fontSize: '12px', color: 'var(--color-text-muted)' }}>
                Validating image quality and extracting Tamil destination text.
              </div>
            </div>
          )}

          {/* Image Preview & OCR Review Grid */}
          {(imagePreview || ocrResult) && (
            <div style={{ marginTop: '1.25rem', borderTop: '1px solid var(--color-border)', paddingTop: '1.25rem' }}>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '1.25rem', alignItems: 'start' }}>
                {/* Captured Image Preview */}
                {imagePreview && (
                  <div style={{ background: '#000000', borderRadius: 'var(--radius-md)', overflow: 'hidden', textAlign: 'center', maxHeight: '240px', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                    <img
                      src={imagePreview}
                      alt="Captured Signboard"
                      style={{ maxWidth: '100%', maxHeight: '240px', objectFit: 'contain' }}
                    />
                  </div>
                )}

                {/* Human-in-the-Loop OCR Verification Field */}
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.4rem' }}>
                    <label style={{ fontSize: '12px', fontWeight: '700', color: 'var(--color-primary-teal)', display: 'flex', alignItems: 'center', gap: '5px' }}>
                      <Edit3 size={13} color="var(--color-secondary-teal)" />
                      <span>Recognized Tamil Text (Edit if needed)</span>
                    </label>

                    {ocrResult?.confidence_score != null && (
                      <span
                        style={{
                          fontSize: '11px',
                          fontWeight: '700',
                          padding: '2px 8px',
                          borderRadius: 'var(--radius-pill)',
                          background: ocrResult.confidence_score >= 0.8 ? '#ECFDF5' : '#FEF3C7',
                          color: ocrResult.confidence_score >= 0.8 ? '#065F46' : '#92400E',
                        }}
                      >
                        Confidence: {Math.round(ocrResult.confidence_score * 100)}%
                      </span>
                    )}
                  </div>

                  <textarea
                    rows={3}
                    value={editableTamilText}
                    onChange={(e) => setEditableTamilText(e.target.value)}
                    placeholder="Recognized Tamil signboard text will appear here. You can also type or paste Tamil text directly..."
                    style={{
                      width: '100%',
                      padding: '0.75rem',
                      borderRadius: 'var(--radius-sm)',
                      border: '1px solid var(--color-border)',
                      fontSize: '15px',
                      fontFamily: 'inherit',
                      resize: 'vertical',
                      marginBottom: '0.5rem',
                      lineHeight: '1.4',
                      color: 'var(--color-primary-teal)',
                      fontWeight: '600',
                    }}
                  />

                  {/* Route Number Pills */}
                  {detectedRouteNumbers.length > 0 && (
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '0.75rem', flexWrap: 'wrap' }}>
                      <span style={{ fontSize: '11px', color: 'var(--color-text-muted)', fontWeight: '600' }}>Detected Route:</span>
                      {detectedRouteNumbers.map((rn, idx) => (
                        <span
                          key={idx}
                          style={{
                            background: 'var(--color-primary-teal)',
                            color: '#FFFFFF',
                            padding: '2px 8px',
                            borderRadius: 'var(--radius-pill)',
                            fontSize: '11px',
                            fontWeight: '700',
                          }}
                        >
                          {rn}
                        </span>
                      ))}
                    </div>
                  )}

                  {/* User Correction Guidance */}
                  <div style={{ fontSize: '11px', color: 'var(--color-text-muted)', marginBottom: '0.75rem', display: 'flex', alignItems: 'flex-start', gap: '4px' }}>
                    <Info size={13} style={{ flexShrink: 0, marginTop: '1px' }} />
                    <span>
                      Human-in-the-loop: Camera OCR can sometimes misread faded Tamil curves. Please verify or correct the text above before translating.
                    </span>
                  </div>

                  <button
                    type="button"
                    onClick={handleApplyTextCorrection}
                    disabled={isTranslating || !editableTamilText.trim()}
                    style={{
                      background: 'var(--color-secondary-teal)',
                      color: '#FFFFFF',
                      border: 'none',
                      borderRadius: 'var(--radius-sm)',
                      padding: '7px 14px',
                      fontSize: '12px',
                      fontWeight: '700',
                      cursor: 'pointer',
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: '5px',
                    }}
                  >
                    <RefreshCw size={12} className={isTranslating ? 'animate-spin' : ''} />
                    <span>Update Translation & Destination Match</span>
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Translation & Destination Match Results */}
        {translationResult && (
          <div style={{ marginBottom: '2rem' }}>
            {/* Target Language Switcher Strip */}
            <div
              style={{
                background: 'var(--color-bg-card)',
                border: '1px solid var(--color-border)',
                borderRadius: 'var(--radius-md)',
                padding: '0.75rem 1.25rem',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                flexWrap: 'wrap',
                gap: '0.75rem',
                marginBottom: '1rem',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <Languages size={16} color="var(--color-secondary-teal)" />
                <span style={{ fontSize: '13px', fontWeight: '700', color: 'var(--color-primary-teal)' }}>
                  Translate Destination into:
                </span>
              </div>

              <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap' }}>
                {languageOptions.map((lang) => {
                  const isSelected = targetLang === lang.code;
                  return (
                    <button
                      key={lang.code}
                      type="button"
                      onClick={() => handleLanguageChange(lang.code)}
                      style={{
                        padding: '4px 10px',
                        borderRadius: 'var(--radius-pill)',
                        border: `1px solid ${isSelected ? 'var(--color-secondary-teal)' : 'var(--color-border)'}`,
                        background: isSelected ? 'var(--color-secondary-teal)' : '#FFFFFF',
                        color: isSelected ? '#FFFFFF' : 'var(--color-primary-teal)',
                        fontSize: '12px',
                        fontWeight: '700',
                        cursor: 'pointer',
                        transition: 'all 0.15s ease',
                      }}
                    >
                      {lang.label} ({lang.native})
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Side-by-Side Tamil & Multilingual Result Card */}
            <div
              style={{
                background: 'var(--color-bg-card)',
                border: '1px solid var(--color-border)',
                borderRadius: 'var(--radius-lg)',
                boxShadow: 'var(--shadow-card)',
                overflow: 'hidden',
                marginBottom: '1.25rem',
              }}
            >
              <div
                style={{
                  padding: '1rem 1.5rem',
                  background: '#FAFCFB',
                  borderBottom: '1px solid var(--color-border)',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  flexWrap: 'wrap',
                  gap: '0.5rem',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Bus size={18} color="var(--color-primary-teal)" />
                  <span style={{ fontWeight: '800', color: 'var(--color-primary-teal)', fontSize: '14px' }}>
                    Signboard Translation Result
                  </span>
                </div>

                <span style={{ fontSize: '11px', color: 'var(--color-text-muted)' }}>
                  Source: {translationResult.source}
                </span>
              </div>

              <div style={{ padding: '1.5rem', display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '1.5rem' }}>
                {/* Left: Original Tamil Signboard */}
                <div
                  style={{
                    background: '#F8FAF9',
                    border: '1px solid var(--color-border)',
                    borderRadius: 'var(--radius-md)',
                    padding: '1.25rem',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                    <div style={{ fontSize: '11px', fontWeight: '700', textTransform: 'uppercase', color: 'var(--color-text-muted)' }}>
                      Original Tamil Destination Board
                    </div>
                    <button
                      type="button"
                      onClick={() => speakDestination(translationResult.original_text, 'ta')}
                      style={{
                        background: '#FFFFFF',
                        border: '1px solid var(--color-border)',
                        borderRadius: 'var(--radius-pill)',
                        padding: '2px 8px',
                        fontSize: '11px',
                        color: 'var(--color-primary-teal)',
                        cursor: 'pointer',
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: '4px',
                        fontWeight: '600',
                      }}
                      title="Listen to Tamil pronunciation"
                    >
                      <Volume2 size={12} />
                      <span>Listen (Tamil)</span>
                    </button>
                  </div>
                  <div style={{ fontSize: '20px', fontWeight: '800', color: 'var(--color-primary-teal)', marginBottom: '0.5rem', lineHeight: '1.3' }}>
                    {translationResult.original_text}
                  </div>
                  {translationResult.route_numbers?.length > 0 && (
                    <div style={{ display: 'inline-block', background: 'var(--color-primary-teal)', color: '#FFFFFF', padding: '2px 8px', borderRadius: 'var(--radius-pill)', fontSize: '11px', fontWeight: '700' }}>
                      Route: {translationResult.route_numbers.join(', ')}
                    </div>
                  )}
                </div>

                {/* Right: Translated Destination in Target Language */}
                <div
                  style={{
                    background: '#F0FDF4',
                    border: '1px solid #BBF7D0',
                    borderRadius: 'var(--radius-md)',
                    padding: '1.25rem',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px', flexWrap: 'wrap', gap: '4px' }}>
                    <span style={{ fontSize: '11px', fontWeight: '700', textTransform: 'uppercase', color: '#065F46' }}>
                      Translated into {translationResult.target_lang_name} ({translationResult.target_lang_native})
                    </span>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <button
                        type="button"
                        onClick={() => speakDestination(translationResult.translated_text, targetLang)}
                        style={{
                          background: '#DCFCE7',
                          border: '1px solid #BBF7D0',
                          borderRadius: 'var(--radius-pill)',
                          padding: '2px 8px',
                          fontSize: '11px',
                          color: '#166534',
                          cursor: 'pointer',
                          display: 'inline-flex',
                          alignItems: 'center',
                          gap: '4px',
                          fontWeight: '700',
                        }}
                        title="Pronounce translated destination aloud"
                      >
                        <Volume2 size={12} />
                        <span>{isSpeaking ? 'Stop Audio' : 'Pronounce Aloud'}</span>
                      </button>
                      <span style={{ fontSize: '10px', background: '#DCFCE7', color: '#166534', padding: '1px 6px', borderRadius: 'var(--radius-pill)', fontWeight: '700' }}>
                        Verified Digits
                      </span>
                    </div>
                  </div>

                  <div style={{ fontSize: '20px', fontWeight: '800', color: '#065F46', marginBottom: '0.5rem', lineHeight: '1.3' }}>
                    {translationResult.translated_text}
                  </div>

                  {translationResult.via_points?.length > 0 && (
                    <div style={{ fontSize: '12px', color: '#166534', fontWeight: '600' }}>
                      Via: {translationResult.via_points.join(', ')}
                    </div>
                  )}
                </div>
              </div>
            </div>

            {/* Destination Network Match & Journey Verification */}
            {matchResult && (
              <div
                style={{
                  background: 'var(--color-bg-card)',
                  border: '1px solid var(--color-border)',
                  borderRadius: 'var(--radius-lg)',
                  boxShadow: 'var(--shadow-card)',
                  padding: '1.5rem',
                  marginBottom: '1.5rem',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '1rem' }}>
                  <MapPin size={18} color="var(--color-secondary-teal)" />
                  <h3 style={{ margin: 0, fontSize: '15px', fontWeight: '800', color: 'var(--color-primary-teal)' }}>
                    Madurai Transit Network Destination Correlation
                  </h3>
                </div>

                {/* Comparison Alert Banner */}
                {matchResult.comparison_with_planned_journey?.has_planned_journey && (
                  <div
                    style={{
                      padding: '1rem',
                      borderRadius: 'var(--radius-md)',
                      marginBottom: '1.25rem',
                      display: 'flex',
                      alignItems: 'flex-start',
                      gap: '0.75rem',
                      background:
                        matchResult.comparison_with_planned_journey.alert_level === 'success'
                          ? '#ECFDF5'
                          : matchResult.comparison_with_planned_journey.alert_level === 'info'
                          ? '#EFF6FF'
                          : '#FEF2F2',
                      border: `1px solid ${
                        matchResult.comparison_with_planned_journey.alert_level === 'success'
                          ? '#A7F3D0'
                          : matchResult.comparison_with_planned_journey.alert_level === 'info'
                          ? '#BFDBFE'
                          : '#FECACA'
                      }`,
                    }}
                  >
                    {matchResult.comparison_with_planned_journey.alert_level === 'success' ? (
                      <CheckCircle2 size={20} color="#059669" style={{ flexShrink: 0, marginTop: '2px' }} />
                    ) : matchResult.comparison_with_planned_journey.alert_level === 'info' ? (
                      <Info size={20} color="#2563EB" style={{ flexShrink: 0, marginTop: '2px' }} />
                    ) : (
                      <AlertTriangle size={20} color="#DC2626" style={{ flexShrink: 0, marginTop: '2px' }} />
                    )}

                    <div>
                      <div
                        style={{
                          fontWeight: '800',
                          fontSize: '13px',
                          color:
                            matchResult.comparison_with_planned_journey.alert_level === 'success'
                              ? '#065F46'
                              : matchResult.comparison_with_planned_journey.alert_level === 'info'
                              ? '#1E40AF'
                              : '#991B1B',
                          marginBottom: '2px',
                        }}
                      >
                        {matchResult.comparison_with_planned_journey.title}
                      </div>
                      <div
                        style={{
                          fontSize: '12px',
                          color:
                            matchResult.comparison_with_planned_journey.alert_level === 'success'
                              ? '#047857'
                              : matchResult.comparison_with_planned_journey.alert_level === 'info'
                              ? '#1D4ED8'
                              : '#B91C1C',
                          lineHeight: '1.4',
                        }}
                      >
                        {matchResult.comparison_with_planned_journey.message}
                      </div>
                    </div>
                  </div>
                )}

                {/* Primary Matched Network Node */}
                {matchResult.primary_match ? (
                  <div
                    style={{
                      background: '#F8FAF9',
                      border: '1px solid var(--color-border)',
                      borderRadius: 'var(--radius-sm)',
                      padding: '1rem',
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      flexWrap: 'wrap',
                      gap: '0.75rem',
                      marginBottom: '1rem',
                    }}
                  >
                    <div>
                      <div style={{ fontSize: '11px', color: 'var(--color-text-muted)', fontWeight: '700', textTransform: 'uppercase' }}>
                        Matched Census Location / Hub
                      </div>
                      <div style={{ fontSize: '16px', fontWeight: '800', color: 'var(--color-primary-teal)' }}>
                        {matchResult.primary_match.location_name}
                      </div>
                      <div style={{ fontSize: '11px', color: 'var(--color-text-secondary)' }}>
                        Type: {matchResult.primary_match.location_type} • Match Method: {matchResult.primary_match.matched_via}
                      </div>
                    </div>

                    <div style={{ textAlign: 'right' }}>
                      <span
                        style={{
                          background: '#ECFDF5',
                          color: '#065F46',
                          border: '1px solid #A7F3D0',
                          padding: '3px 9px',
                          borderRadius: 'var(--radius-pill)',
                          fontSize: '11px',
                          fontWeight: '700',
                          display: 'inline-block',
                          marginBottom: '4px',
                        }}
                      >
                        {Math.round(matchResult.primary_match.confidence * 100)}% Match
                      </span>

                      <div>
                        <button
                          type="button"
                          onClick={() => {
                            navigate('/app', {
                              state: {
                                destination: matchResult.primary_match.location_name,
                              },
                            });
                          }}
                          style={{
                            background: 'none',
                            border: 'none',
                            color: 'var(--color-secondary-teal)',
                            fontSize: '12px',
                            fontWeight: '700',
                            cursor: 'pointer',
                            display: 'inline-flex',
                            alignItems: 'center',
                            gap: '3px',
                            padding: 0,
                          }}
                        >
                          <span>Plan route to this place</span>
                          <ArrowRight size={12} />
                        </button>
                      </div>
                    </div>
                  </div>
                ) : (
                  <div style={{ fontSize: '12.5px', color: 'var(--color-text-muted)', padding: '0.75rem 0' }}>
                    No exact Census village or town could be verified from this text.
                  </div>
                )}

                {/* Mandatory Safety Warning */}
                <div
                  style={{
                    background: '#FFFBEB',
                    border: '1px solid #FDE68A',
                    borderRadius: 'var(--radius-sm)',
                    padding: '0.75rem 1rem',
                    display: 'flex',
                    alignItems: 'flex-start',
                    gap: '8px',
                    fontSize: '11.5px',
                    color: '#92400E',
                    lineHeight: '1.4',
                  }}
                >
                  <ShieldAlert size={16} color="#B45309" style={{ flexShrink: 0, marginTop: '1px' }} />
                  <div>
                    <strong>Mandatory Travel Advisory:</strong> {matchResult.safety_warning}
                  </div>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
