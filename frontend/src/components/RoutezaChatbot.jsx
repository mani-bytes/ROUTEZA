import React, { useState, useRef, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  MessageCircle,
  X,
  Send,
  Sparkles,
  ArrowRight,
  Compass,
  RotateCcw,
  Mic,
  MicOff,
  Volume2,
  VolumeX,
  Square,
} from 'lucide-react';
import { sendChatMessage } from '../services/api';

const SPEECH_LANG_MAP = {
  en: 'en-IN',
  ta: 'ta-IN',
  ml: 'ml-IN',
  te: 'te-IN',
  kn: 'kn-IN',
  hi: 'hi-IN',
};

const LANG_LABEL_MAP = {
  en: 'English',
  ta: 'Tamil',
  ml: 'Malayalam',
  te: 'Telugu',
  kn: 'Kannada',
  hi: 'Hindi',
};

const INITIAL_MESSAGE = {
  role: 'assistant',
  content:
    'Vanakkam! I am ROUTEZA Voice & Text Assistant. Type or tap the microphone to ask about Madurai district bus routes, reliability scores, community fare reports, or Tamil signboard words.',
  source: 'SYSTEM_WELCOME',
  suggested_route: null,
};

const STARTER_PROMPTS = [
  'Best reliable route from Krishnan Kovil to Madurai at 8 AM',
  'What does வழியாக mean?',
  'How many community reports are logged?',
];

function cleanTextForSpeech(raw) {
  if (!raw) return '';
  return raw
    .replace(/\*\*/g, '')
    .replace(/\*/g, '')
    .replace(/`/g, '')
    .replace(/#+/g, '')
    .replace(/→/g, ' to ')
    .replace(/•/g, ', ')
    .replace(/\s*\|\s*/g, ', ')
    .replace(/\n+/g, '. ')
    .replace(/\s{2,}/g, ' ')
    .trim();
}

export default function RoutezaChatbot() {
  const navigate = useNavigate();
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState([INITIAL_MESSAGE]);
  const [input, setInput] = useState('');
  const [language, setLanguage] = useState('en');
  const [isLoading, setIsLoading] = useState(false);
  const [quickActions, setQuickActions] = useState(STARTER_PROMPTS);

  // Voice Recognition (STT) & Speech Synthesis (TTS) state
  const [isListening, setIsListening] = useState(false);
  const [interimText, setInterimText] = useState('');
  const [voiceError, setVoiceError] = useState(null);
  const [autoSpeak, setAutoSpeak] = useState(true);
  const [speakingMsgIdx, setSpeakingMsgIdx] = useState(null);

  const endRef = useRef(null);
  const recognitionRef = useRef(null);
  const finalTranscriptRef = useRef('');
  const handleSendRef = useRef(null);

  const speechRecSupported =
    typeof window !== 'undefined' &&
    Boolean(window.SpeechRecognition || window.webkitSpeechRecognition);
  const speechSynthSupported =
    typeof window !== 'undefined' && Boolean(window.speechSynthesis);

  useEffect(() => {
    if (isOpen && endRef.current) {
      endRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, isOpen, isLoading, interimText]);

  const stopSpeaking = useCallback(() => {
    if (speechSynthSupported) {
      window.speechSynthesis.cancel();
    }
    setSpeakingMsgIdx(null);
  }, [speechSynthSupported]);

  const speakText = useCallback(
    (text, msgIdx = null, langOverride = null) => {
      if (!speechSynthSupported) return;
      window.speechSynthesis.cancel();
      const cleaned = cleanTextForSpeech(text);
      if (!cleaned) return;

      const utterance = new SpeechSynthesisUtterance(cleaned);
      const targetLang = SPEECH_LANG_MAP[langOverride || language] || 'en-IN';
      utterance.lang = targetLang;
      utterance.rate = 0.98;

      // Pick matching installed voice if available
      const voices = window.speechSynthesis.getVoices() || [];
      const exactVoice = voices.find((v) => v.lang?.toLowerCase() === targetLang.toLowerCase());
      const prefixVoice = voices.find((v) =>
        v.lang?.toLowerCase().startsWith((langOverride || language).toLowerCase())
      );
      if (exactVoice || prefixVoice) {
        utterance.voice = exactVoice || prefixVoice;
      }

      utterance.onstart = () => setSpeakingMsgIdx(msgIdx);
      utterance.onend = () => setSpeakingMsgIdx(null);
      utterance.onerror = () => setSpeakingMsgIdx(null);

      window.speechSynthesis.speak(utterance);
    },
    [speechSynthSupported, language]
  );

  const stopListening = useCallback(() => {
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch {
        // Ignore already-stopped recognition
      }
      recognitionRef.current = null;
    }
    setIsListening(false);
    setInterimText('');
  }, []);

  // Cleanup speech APIs on unmount or panel close
  useEffect(() => {
    if (!isOpen) {
      stopListening();
      stopSpeaking();
    }
  }, [isOpen, stopListening, stopSpeaking]);

  useEffect(() => {
    return () => {
      stopListening();
      stopSpeaking();
    };
  }, [stopListening, stopSpeaking]);

  const handleSend = useCallback(
    async (rawText, options = {}) => {
      const text = (rawText ?? input).trim();
      if (!text || isLoading) return;

      setVoiceError(null);
      const userMsg = { role: 'user', content: text, viaVoice: Boolean(options.viaVoice) };
      const nextHistory = [...messages.filter((m) => m.source !== 'SYSTEM_WELCOME'), userMsg]
        .slice(-8)
        .map((m) => ({ role: m.role, content: m.content }));

      const botMsgIdx = messages.length + 1;
      setMessages((prev) => [...prev, userMsg]);
      setInput('');
      setIsLoading(true);

      try {
        const res = await sendChatMessage({
          message: text,
          history: nextHistory,
          language,
        });

        const reply = res.reply || 'Sorry, I could not generate a reply.';
        setMessages((prev) => [
          ...prev,
          {
            role: 'assistant',
            content: reply,
            source: res.source || 'ASSISTANT',
            suggested_route: res.suggested_route || null,
          },
        ]);

        if (Array.isArray(res.quick_actions) && res.quick_actions.length > 0) {
          setQuickActions(res.quick_actions);
        }

        // Auto-speak reply if enabled (or if the user asked via voice)
        if ((autoSpeak || options.viaVoice) && speechSynthSupported) {
          speakText(reply, botMsgIdx, language);
        }
      } catch (err) {
        setMessages((prev) => [
          ...prev,
          {
            role: 'assistant',
            content: err.message || 'Unable to reach ROUTEZA Assistant right now. Please try again.',
            source: 'ERROR',
            suggested_route: null,
          },
        ]);
      } finally {
        setIsLoading(false);
      }
    },
    [input, isLoading, messages, language, autoSpeak, speechSynthSupported, speakText]
  );

  // Keep latest send callback in ref for Web Speech event handlers
  useEffect(() => {
    handleSendRef.current = handleSend;
  }, [handleSend]);

  const toggleVoiceListening = () => {
    if (isListening) {
      stopListening();
      return;
    }

    setVoiceError(null);
    stopSpeaking();

    if (!speechRecSupported) {
      setVoiceError('Voice recognition requires Chrome or Edge browser. You can still type below.');
      return;
    }

    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    const recognition = new SpeechRecognition();
    recognition.lang = SPEECH_LANG_MAP[language] || 'en-IN';
    recognition.interimResults = true;
    recognition.continuous = false;
    recognition.maxAlternatives = 1;

    finalTranscriptRef.current = '';

    recognition.onstart = () => {
      setIsListening(true);
      setInterimText('');
    };

    recognition.onresult = (event) => {
      let interim = '';
      let finalChunk = '';
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const transcript = event.results[i][0].transcript;
        if (event.results[i].isFinal) {
          finalChunk += transcript;
        } else {
          interim += transcript;
        }
      }
      if (finalChunk) {
        finalTranscriptRef.current += ` ${finalChunk}`;
      }
      const preview = `${finalTranscriptRef.current} ${interim}`.trim();
      setInterimText(preview);
      setInput(preview);
    };

    recognition.onerror = (event) => {
      if (event.error === 'not-allowed' || event.error === 'service-not-allowed') {
        setVoiceError('Microphone access was denied. Please allow mic permission in your browser.');
      } else if (event.error === 'no-speech') {
        setVoiceError('No speech detected. Tap the microphone and try speaking clearly.');
      } else if (event.error !== 'aborted') {
        setVoiceError(`Voice error: ${event.error}. Please try again.`);
      }
      setIsListening(false);
      setInterimText('');
    };

    recognition.onend = () => {
      const captured = finalTranscriptRef.current.trim();
      setIsListening(false);
      setInterimText('');
      recognitionRef.current = null;
      if (captured && handleSendRef.current) {
        handleSendRef.current(captured, { viaVoice: true });
      }
    };

    recognitionRef.current = recognition;
    try {
      recognition.start();
    } catch {
      setVoiceError('Could not start microphone. Please try again.');
      setIsListening(false);
    }
  };

  const handleLoadRoute = (sr) => {
    const params = new URLSearchParams({
      from: sr.from,
      to: sr.to,
      time: sr.time || '08:00',
      preference: sr.preference || 'Fastest',
    });
    navigate(`/app?${params.toString()}`);
    if (window.innerWidth <= 640) {
      setIsOpen(false);
    }
  };

  const handleReset = () => {
    stopListening();
    stopSpeaking();
    setVoiceError(null);
    setMessages([INITIAL_MESSAGE]);
    setQuickActions(STARTER_PROMPTS);
    setInput('');
  };

  return (
    <div className="rtz-chat-root">
      {isOpen && (
        <section className="rtz-chat-panel" aria-label="ROUTEZA Voice Transit Assistant">
          {/* Header */}
          <div className="rtz-chat-header">
            <div className="rtz-chat-header-info">
              <div className="rtz-chat-avatar">
                <Sparkles size={16} />
              </div>
              <div>
                <h3 className="rtz-chat-title">ROUTEZA Voice AI</h3>
                <span className="rtz-chat-subtitle">Speak or Type · Live Transit Data</span>
              </div>
            </div>

            <div className="rtz-chat-header-actions">
              <select
                className="rtz-chat-lang-select"
                value={language}
                onChange={(e) => {
                  stopListening();
                  setLanguage(e.target.value);
                }}
                aria-label="Voice and response language"
                title="Voice & reply language"
              >
                <option value="en">EN</option>
                <option value="ta">தமிழ்</option>
                <option value="ml">മലയാളം</option>
                <option value="te">తెలుగు</option>
                <option value="kn">ಕನ್ನಡ</option>
                <option value="hi">हिन्दी</option>
              </select>

              {speechSynthSupported && (
                <button
                  type="button"
                  className={`rtz-chat-icon-btn ${autoSpeak ? 'btn-active-audio' : ''}`}
                  onClick={() => {
                    if (autoSpeak) stopSpeaking();
                    setAutoSpeak(!autoSpeak);
                  }}
                  title={autoSpeak ? 'Auto-speak ON (click to mute)' : 'Auto-speak OFF (click to enable)'}
                  aria-label={autoSpeak ? 'Mute automatic voice readout' : 'Enable automatic voice readout'}
                >
                  {autoSpeak ? <Volume2 size={15} /> : <VolumeX size={15} />}
                </button>
              )}

              <button
                type="button"
                className="rtz-chat-icon-btn"
                onClick={handleReset}
                title="Clear conversation"
                aria-label="Clear conversation"
              >
                <RotateCcw size={15} />
              </button>
              <button
                type="button"
                className="rtz-chat-icon-btn"
                onClick={() => setIsOpen(false)}
                title="Close assistant"
                aria-label="Close assistant"
              >
                <X size={17} />
              </button>
            </div>
          </div>

          {/* Messages */}
          <div className="rtz-chat-messages">
            {messages.map((msg, idx) => (
              <div key={idx} className={`rtz-chat-bubble-row ${msg.role === 'user' ? 'row-user' : 'row-bot'}`}>
                <div className={`rtz-chat-bubble ${msg.role === 'user' ? 'bubble-user' : 'bubble-bot'}`}>
                  <div className="rtz-chat-text">{msg.content}</div>

                  {msg.suggested_route && (
                    <div className="rtz-chat-route-card">
                      <div className="rtz-chat-rc-top">
                        <span className="rtz-chat-rc-title">
                          <Compass size={13} />
                          {msg.suggested_route.from} → {msg.suggested_route.to}
                        </span>
                        <span className="rtz-chat-rc-pref">{msg.suggested_route.preference}</span>
                      </div>
                      <div className="rtz-chat-rc-meta">
                        {msg.suggested_route.travel_time_min != null && (
                          <span>{Math.round(msg.suggested_route.travel_time_min)}m</span>
                        )}
                        <span>
                          {msg.suggested_route.transfers === 0
                            ? 'Direct'
                            : `${msg.suggested_route.transfers} transfer(s)`}
                        </span>
                        {msg.suggested_route.reliability_score != null && (
                          <span>{Math.round(msg.suggested_route.reliability_score * 100)}% Reliable</span>
                        )}
                      </div>
                      <button
                        type="button"
                        className="rtz-chat-load-btn"
                        onClick={() => handleLoadRoute(msg.suggested_route)}
                      >
                        <span>Load in Planner</span>
                        <ArrowRight size={13} />
                      </button>
                    </div>
                  )}

                  <div className="rtz-chat-meta-row">
                    {msg.role === 'user' && msg.viaVoice && (
                      <span className="rtz-chat-voice-pill">
                        <Mic size={10} /> Voice
                      </span>
                    )}

                    {msg.role === 'assistant' && msg.source && msg.source !== 'SYSTEM_WELCOME' && (
                      <span className="rtz-chat-source-tag">
                        {msg.source === 'GEMINI_GROUNDED_CHAT'
                          ? 'Gemini · Grounded'
                          : msg.source === 'DETERMINISTIC_FALLBACK'
                            ? 'Offline Lookup'
                            : 'Notice'}
                      </span>
                    )}

                    {msg.role === 'assistant' && speechSynthSupported && msg.source !== 'ERROR' && (
                      <button
                        type="button"
                        className={`rtz-chat-speak-btn ${speakingMsgIdx === idx ? 'is-speaking' : ''}`}
                        onClick={() => {
                          if (speakingMsgIdx === idx) {
                            stopSpeaking();
                          } else {
                            speakText(msg.content, idx, language);
                          }
                        }}
                        title={speakingMsgIdx === idx ? 'Stop speaking' : 'Listen to this reply'}
                      >
                        {speakingMsgIdx === idx ? <Square size={10} /> : <Volume2 size={11} />}
                        <span>{speakingMsgIdx === idx ? 'Stop' : 'Listen'}</span>
                      </button>
                    )}
                  </div>
                </div>
              </div>
            ))}

            {isListening && (
              <div className="rtz-chat-listening-bar">
                <span className="rtz-listen-dot" />
                <span>
                  Listening in <strong>{LANG_LABEL_MAP[language] || 'English'}</strong>
                  {interimText ? `: "${interimText}"` : '… speak now'}
                </span>
              </div>
            )}

            {isLoading && (
              <div className="rtz-chat-bubble-row row-bot">
                <div className="rtz-chat-bubble bubble-bot rtz-chat-typing">
                  <span />
                  <span />
                  <span />
                </div>
              </div>
            )}
            <div ref={endRef} />
          </div>

          {voiceError && (
            <div className="rtz-chat-voice-error">
              <span>{voiceError}</span>
              <button type="button" onClick={() => setVoiceError(null)} aria-label="Dismiss notice">
                <X size={12} />
              </button>
            </div>
          )}

          {/* Quick Suggestion Chips */}
          {quickActions.length > 0 && !isLoading && !isListening && (
            <div className="rtz-chat-chips">
              {quickActions.slice(0, 3).map((q, i) => (
                <button
                  key={i}
                  type="button"
                  className="rtz-chat-chip"
                  onClick={() => handleSend(q)}
                >
                  {q}
                </button>
              ))}
            </div>
          )}

          {/* Input Bar with Mic Button */}
          <form
            className="rtz-chat-input-bar"
            onSubmit={(e) => {
              e.preventDefault();
              handleSend();
            }}
          >
            <button
              type="button"
              className={`rtz-chat-mic-btn ${isListening ? 'mic-active' : ''}`}
              onClick={toggleVoiceListening}
              disabled={isLoading}
              aria-label={isListening ? 'Stop voice recognition' : 'Start voice recognition'}
              title={
                speechRecSupported
                  ? isListening
                    ? 'Tap to stop listening'
                    : `Tap to speak (${LANG_LABEL_MAP[language] || 'English'})`
                  : 'Voice input requires Chrome or Edge'
              }
            >
              {isListening ? <MicOff size={16} /> : <Mic size={16} />}
            </button>

            <input
              type="text"
              className="rtz-chat-input"
              placeholder={isListening ? 'Listening…' : 'Ask or tap mic to speak...'}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              disabled={isLoading}
              maxLength={600}
            />

            <button
              type="submit"
              className="rtz-chat-send-btn"
              disabled={isLoading || !input.trim()}
              aria-label="Send message"
            >
              <Send size={16} />
            </button>
          </form>
        </section>
      )}

      {/* Floating Launcher Button */}
      <button
        type="button"
        className={`rtz-chat-fab ${isOpen ? 'fab-open' : ''}`}
        onClick={() => setIsOpen(!isOpen)}
        aria-label={isOpen ? 'Close ROUTEZA Voice AI' : 'Open ROUTEZA Voice AI'}
        title="Ask ROUTEZA Voice AI"
      >
        {isOpen ? (
          <X size={22} />
        ) : (
          <>
            <Mic size={19} />
            <span className="rtz-chat-fab-label">Voice AI</span>
          </>
        )}
      </button>
    </div>
  );
}
