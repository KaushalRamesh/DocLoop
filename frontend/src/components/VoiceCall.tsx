// @ts-nocheck
import { useEffect, useMemo, useRef, useState } from 'react';
import {
  getApiErrorMessage,
  getSarvamReply,
  startVoiceSession,
  submitVoiceSessionResult,
} from '../api';
import { DEFAULT_LANGUAGE, SARVAM_LANGUAGE_OPTIONS } from '../languages';

const STATUS_LABEL = {
  idle: 'Ready to start',
  connecting: 'Connecting...',
  speaking: 'AI speaking...',
  listening: 'Listening...',
  processing: 'Thinking...',
  ended: 'Call ended',
  error: 'Connection issue',
};

function safeText(value) {
  if (typeof value !== 'string') {
    return '';
  }
  return value.trim();
}

function buildSummary(transcript, durationSeconds, urgency) {
  const assistantLines = transcript
    .filter((line) => line.role === 'assistant')
    .map((line) => line.text)
    .slice(-3);

  const summary = [
    `Urgency discussed: ${urgency}`,
    `Consultation duration: ${durationSeconds}s`,
  ];

  assistantLines.forEach((line, idx) => {
    summary.push(`Key point ${idx + 1}: ${line}`);
  });

  if (assistantLines.length === 0) {
    summary.push('No assistant summary lines were captured in transcript.');
  }

  return summary;
}

export default function VoiceCall({
  patientName,
  urgency,
  symptomsummary,
  preferredDate,
  sessionType = 'triage',
  email,
  language = DEFAULT_LANGUAGE,
}) {
  const [status, setStatus] = useState('idle');
  const [error, setError] = useState('');
  const [transcript, setTranscript] = useState([]);
  const [sessionId, setSessionId] = useState('');
  const [summaryPoints, setSummaryPoints] = useState([]);
  const [isSendingResult, setIsSendingResult] = useState(false);
  const [emailConfirmation, setEmailConfirmation] = useState(null);
  const [inputText, setInputText] = useState('');
  const [selectedLanguage, setSelectedLanguage] = useState(language || DEFAULT_LANGUAGE);

  const recognitionRef = useRef(null);
  const audioRef = useRef(null);
  const callStartedAtRef = useRef(0);
  const transcriptRef = useRef([]);
  const submittedSessionRef = useRef(false);
  const activeRef = useRef(false);
  const statusRef = useRef(status);
  const selectedLanguageRef = useRef(selectedLanguage);
  const recognitionRetryCountRef = useRef(0);

  const triageUrgency = useMemo(() => urgency || 'MEDIUM', [urgency]);
  const resolvedPatientName = useMemo(() => safeText(patientName) || 'Patient', [patientName]);
  const resolvedSymptoms = useMemo(
    () => safeText(symptomsummary) || 'General symptoms discussed during triage.',
    [symptomsummary]
  );
  const resolvedDate = useMemo(
    () => preferredDate || new Date().toISOString().slice(0, 10),
    [preferredDate]
  );

  const backendBase =
    import.meta.env.VITE_CARELOOP_BACKEND_URL ||
    (import.meta.env.DEV ? '/api' : window.location.origin);
  const bypassVoiceRateLimit =
    String(import.meta.env.VITE_BYPASS_VOICE_RATE_LIMIT || '').toLowerCase() === 'true';
  const sarvamBrowserUrl = `${String(backendBase).replace(/\/$/, '')}/voice/sarvam-browser`;

  const recognitionSupported =
    typeof window !== 'undefined' &&
    Boolean(window.SpeechRecognition || window.webkitSpeechRecognition);

  const isCallActive = Boolean(sessionId && status !== 'ended');

  useEffect(() => {
    setSelectedLanguage(language || DEFAULT_LANGUAGE);
  }, [language]);

  useEffect(() => {
    selectedLanguageRef.current = selectedLanguage;
  }, [selectedLanguage]);

  function appendTranscriptEntry(role, text) {
    const clean = safeText(text);
    if (!clean) {
      return;
    }

    setTranscript((prev) => {
      const last = prev[prev.length - 1];
      if (last && last.role === role && last.text === clean) {
        return prev;
      }

      const next = [
        ...prev,
        {
          id: `${Date.now()}-${prev.length}`,
          role,
          text: clean,
          timestamp: new Date().toLocaleTimeString(),
        },
      ];
      transcriptRef.current = next;
      return next;
    });
  }

  function stopRecognition() {
    if (!recognitionRef.current) {
      return;
    }

    try {
      recognitionRef.current.onend = null;
      recognitionRef.current.stop();
    } catch {
      // no-op
    }
  }

  function stopAudio() {
    if (!audioRef.current) {
      return;
    }

    try {
      audioRef.current.pause();
    } catch {
      // no-op
    }

    audioRef.current = null;
  }

  function sanitizeAssistantText(text) {
    return String(text)
      .replace(/<think>[\s\S]*?(?:<\/think>|$)/gi, ' ')
      .replace(/\[think\][\s\S]*?(?:\[\/think\]|$)/gi, ' ')
      .replace(/```(?:thinking|analysis)[\s\S]*?```/gi, ' ')
      .replace(/\s+/g, ' ')
      .trim();
  }

  function resolveRecognitionLanguage(languageCode) {
    return languageCode || DEFAULT_LANGUAGE;
  }

  async function ensureMicrophonePermission() {
    if (!navigator?.mediaDevices?.getUserMedia) {
      return true;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      stream.getTracks().forEach((track) => track.stop());
      return true;
    } catch {
      setError('Microphone permission is blocked. Please allow mic access or use typed input.');
      return false;
    }
  }

  async function speakWithSarvam(text) {
    const clean = safeText(text);
    if (!clean) {
      return;
    }

    console.log(`[TTS] Attempting to speak ${clean.length} chars:`, clean);
    setStatus('speaking');

    try {
      const response = await fetch(sarvamBrowserUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          text: clean,
          sampleRate: 24000,
          language: selectedLanguageRef.current,
        }),
      });

      if (!response.ok) {
        const message = await response.text();
        console.error(`[TTS] Sarvam TTS failed (${response.status}):`, message);
        throw new Error(`Sarvam TTS failed (${response.status}): ${message}`);
      }

      const audioBlob = await response.blob();
      console.log(`[TTS] Received audio blob of ${audioBlob.size} bytes`);
      const audioUrl = URL.createObjectURL(audioBlob);

      await new Promise((resolve, reject) => {
        const audio = new Audio(audioUrl);
        audioRef.current = audio;

        audio.onended = () => {
          console.log('[TTS] Audio playback completed');
          URL.revokeObjectURL(audioUrl);
          resolve(null);
        };

        audio.onerror = (err) => {
          console.error('[TTS] Audio playback error:', err);
          URL.revokeObjectURL(audioUrl);
          reject(new Error('Audio playback failed.'));
        };

        audio.play().catch((playError) => {
          console.error('[TTS] Audio play() failed:', playError);
          URL.revokeObjectURL(audioUrl);
          reject(playError);
        });
      });
    } catch (error) {
      console.error('[TTS] speakWithSarvam failed:', error);
      // Don't throw — let the conversation continue even if TTS fails
      setError(`Voice playback issue: ${error.message}. Continuing with text.`);
    }
  }

  async function sendSessionResult(durationSeconds, completed = true) {
    if (!sessionId || submittedSessionRef.current) {
      return;
    }

    submittedSessionRef.current = true;
    setIsSendingResult(true);

    try {
      const response = await submitVoiceSessionResult({
        session_id: sessionId,
        transcript: transcriptRef.current.map((line) => ({
          role: line.role,
          text: line.text,
        })),
        duration_seconds: durationSeconds,
        urgency: triageUrgency,
        patient_name: resolvedPatientName,
        session_type: sessionType,
        language: selectedLanguageRef.current,
        completed,
        email: email?.trim(),
      });

      setEmailConfirmation(response.email_confirmation || null);
    } catch {
      // Keep UX smooth even if audit write fails.
    } finally {
      setIsSendingResult(false);
    }
  }

  async function handleUserUtterance(userText) {
    const clean = safeText(userText);
    if (!clean || !sessionId || !activeRef.current) {
      return;
    }

    appendTranscriptEntry('user', clean);
    setStatus('processing');

    try {
      const reply = await getSarvamReply({
        session_id: sessionId,
        user_message: clean,
        language: selectedLanguageRef.current,
      });

      const assistantText = sanitizeAssistantText(safeText(reply.assistant_message));
      if (assistantText) {
        appendTranscriptEntry('assistant', assistantText);
        await speakWithSarvam(assistantText);
      }

      if (activeRef.current) {
        setStatus('listening');
      }
    } catch (replyError) {
      setStatus('error');
      setError(getApiErrorMessage(replyError, 'Failed to generate assistant response.'));
    }
  }

  function startRecognitionLoop() {
    if (!recognitionSupported || !activeRef.current) {
      return;
    }

    const SpeechRecognitionCtor =
      window.SpeechRecognition || window.webkitSpeechRecognition;

    const recognition = new SpeechRecognitionCtor();
    recognition.lang = resolveRecognitionLanguage(selectedLanguageRef.current);
    recognition.interimResults = false;
    recognition.continuous = true;

    recognition.onresult = (event) => {
      let finalText = '';
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const result = event.results[i];
        const text = safeText(result?.[0]?.transcript || '');
        if (!text) {
          continue;
        }
        if (result.isFinal) {
          finalText += `${text} `;
        }
      }

      const cleanFinal = safeText(finalText);
      if (cleanFinal) {
        recognitionRetryCountRef.current = 0;
        stopRecognition();
        handleUserUtterance(cleanFinal).finally(() => {
          if (activeRef.current) {
            startRecognitionLoop();
          }
        });
      }
    };

    recognition.onerror = (event) => {
      if (!activeRef.current) {
        return;
      }

      const reason = safeText(event?.error || 'speech recognition failed');

      if (reason === 'no-speech' || reason === 'aborted' || reason === 'network') {
        recognitionRetryCountRef.current += 1;
        if (recognitionRetryCountRef.current <= 4) {
          setStatus('listening');
          setError('Listening... if mic still fails, continue by typing below.');
          setTimeout(() => {
            if (activeRef.current && statusRef.current !== 'ended') {
              startRecognitionLoop();
            }
          }, 350);
          return;
        }
      }

      if (reason === 'not-allowed' || reason === 'service-not-allowed') {
        setError('Microphone access denied. Please allow mic permission or use typed input.');
      } else if (reason === 'audio-capture') {
        setError('No microphone detected. You can continue using typed input.');
      } else if (reason === 'language-not-supported') {
        setError('Selected speech language is not supported by this browser. You can continue typing.');
      } else {
        setError(`Speech recognition issue: ${reason}. You can continue by typing below.`);
      }

      setStatus('listening');
      stopRecognition();
    };

    recognition.onend = () => {
      if (
        activeRef.current &&
        statusRef.current !== 'ended' &&
        statusRef.current !== 'processing' &&
        statusRef.current !== 'speaking'
      ) {
        try {
          recognition.start();
        } catch {
          // no-op
        }
      }
    };

    recognitionRef.current = recognition;

    try {
      recognition.start();
      setStatus('listening');
    } catch {
      setError('Unable to start microphone recognition.');
    }
  }

  useEffect(() => {
    statusRef.current = status;
  }, [status]);

  useEffect(() => {
    if (!isCallActive || !recognitionSupported || status !== 'listening') {
      return;
    }

    stopRecognition();
    startRecognitionLoop();
  }, [selectedLanguage]);

  async function handleStartCall() {
    if (isCallActive) {
      return;
    }

    setError('');
    setStatus('connecting');
    setTranscript([]);
    transcriptRef.current = [];
    setSummaryPoints([]);
    submittedSessionRef.current = false;
    activeRef.current = true;
    callStartedAtRef.current = Date.now();

    try {
      const sessionPatientName = bypassVoiceRateLimit
        ? `${resolvedPatientName} ${Date.now()}`
        : resolvedPatientName;

      const session = await startVoiceSession({
        patient_name: sessionPatientName,
        urgency: triageUrgency,
        symptoms_summary: resolvedSymptoms,
        preferred_date: resolvedDate,
        session_type: sessionType,
        language: selectedLanguageRef.current,
        email: email?.trim(),
      });

      const firstMessage =
        safeText(session.first_message) ||
        'Hello, I am your CARELOOP health assistant. I am here to help with your next steps.';

      setSessionId(session.session_id);
      appendTranscriptEntry('assistant', firstMessage);
      await speakWithSarvam(firstMessage);

      if (!activeRef.current) {
        return;
      }

      if (recognitionSupported) {
        const micReady = await ensureMicrophonePermission();
        if (micReady) {
          startRecognitionLoop();
        } else {
          setStatus('listening');
        }
      } else {
        setStatus('listening');
        setError(
          'Browser speech recognition is not supported here. Use the text box below to continue.'
        );
      }
    } catch (startError) {
      activeRef.current = false;
      setStatus('error');
      setError(getApiErrorMessage(startError, 'Unable to start voice consultation.'));
    }
  }

  async function handleEndCall() {
    activeRef.current = false;
    stopRecognition();
    stopAudio();
    setStatus('ended');

    if (error.toLowerCase().includes('speech recognition issue')) {
      setError('');
    }

    const duration = callStartedAtRef.current
      ? Math.max(1, Math.round((Date.now() - callStartedAtRef.current) / 1000))
      : 0;

    setSummaryPoints(buildSummary(transcriptRef.current, duration, triageUrgency));
    await sendSessionResult(duration, true);
  }

  async function handleSendTypedMessage() {
    const clean = safeText(inputText);
    if (!clean || !sessionId || status === 'ended') {
      return;
    }

    setInputText('');
    await handleUserUtterance(clean);
  }

  function handleStartOver() {
    activeRef.current = false;
    stopRecognition();
    stopAudio();

    setStatus('idle');
    setError('');
    setTranscript([]);
    transcriptRef.current = [];
    setSummaryPoints([]);
    setSessionId('');
    submittedSessionRef.current = false;
    setInputText('');
  }

  useEffect(() => {
    return () => {
      activeRef.current = false;
      stopRecognition();
      stopAudio();
    };
  }, []);

  function renderLanguageSelector() {
    return (
      <div>
        <label
          htmlFor="lang-select"
          style={{
            fontSize: '0.75rem',
            color: '#9db0ca',
            display: 'block',
            marginBottom: '0.25rem',
          }}
        >
          Language
        </label>
        <select
          id="lang-select"
          value={selectedLanguage}
          onChange={(e) => setSelectedLanguage(e.target.value)}
          style={{
            padding: '0.625rem 0.875rem',
            borderRadius: '0.4rem',
            border: '1px solid rgba(36,198,193,0.32)',
            background: 'rgba(12,18,33,0.95)',
            color: '#eaf2ff',
            fontSize: '0.9rem',
            cursor: 'pointer',
            fontWeight: '500',
            minWidth: '140px',
          }}
        >
          {SARVAM_LANGUAGE_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      </div>
    );
  }

  return (
    <section className="voice-card" aria-live="polite">
      <div className="voice-card-header">
        <span className={`voice-urgency-badge ${triageUrgency}`}>{triageUrgency}</span>
        <span className="voice-hint">
          Your {sessionType === 'booking' ? 'AI booking assistant' : 'AI health assistant'} will
          guide you in the selected Sarvam language.
        </span>
      </div>

      {!isCallActive && status !== 'ended' && (
        <>
          <div style={{ display: 'flex', justifyContent: 'center', marginBottom: '1rem' }}>
            {renderLanguageSelector()}
          </div>
          <button type="button" className="voice-start-btn" onClick={handleStartCall}>
            Start Voice Consultation
          </button>
        </>
      )}

      {isCallActive && (
        <div className="voice-live">
          <div style={{ textAlign: 'center', marginBottom: '1.5rem' }}>
            <div className="voice-mic-wrap" style={{ marginBottom: '1rem' }}>
              <span className="voice-pulse-ring" />
              <span className="voice-mic-icon" aria-hidden="true">
                Mic
              </span>
            </div>
            <div
              style={{
                display: 'flex',
                justifyContent: 'center',
                alignItems: 'center',
                gap: '2rem',
                flexWrap: 'wrap',
              }}
            >
              <p className="voice-status" style={{ margin: 0 }}>
                {STATUS_LABEL[status]}
              </p>
              {renderLanguageSelector()}
            </div>
          </div>

          <div className="voice-transcript-panel">
            {transcript.length === 0 && (
              <p className="voice-transcript-empty">Waiting for live transcript...</p>
            )}
            {transcript.map((line) => (
              <div key={line.id} className={`voice-line ${line.role}`}>
                <span className="voice-line-role">{line.role}</span>
                <p className="voice-line-text">{line.text}</p>
              </div>
            ))}
          </div>

          <div className="voice-typed-row">
            <input
              type="text"
              className="voice-typed-input"
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              placeholder="Type if mic recognition is unavailable..."
            />
            <button type="button" className="voice-typed-send" onClick={handleSendTypedMessage}>
              Send
            </button>
          </div>

          <button type="button" className="voice-end-btn" onClick={handleEndCall}>
            End Call
          </button>
        </div>
      )}

      {status === 'ended' && (
        <div className="voice-complete">
          <h3>Consultation Complete</h3>
          <p className="voice-status">{isSendingResult ? 'Saving call result...' : 'Saved'}</p>
          {emailConfirmation && <p className="voice-email-confirmation">{emailConfirmation}</p>}
          <ul className="voice-summary-list">
            {summaryPoints.map((point, idx) => (
              <li key={`${idx}-${point}`}>{point}</li>
            ))}
          </ul>
          <button type="button" className="voice-start-over-btn" onClick={handleStartOver}>
            Start Over
          </button>
        </div>
      )}

      {error && <p className="voice-error">{error}</p>}
      {sessionId && <p className="voice-session-id">Session ID: {sessionId}</p>}
    </section>
  );
}
