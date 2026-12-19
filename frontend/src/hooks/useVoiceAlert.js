import { useEffect, useState } from 'react';
import { speakAlert, stopSpeaking, voiceNote } from '../utils/voiceAlert';

// Speaks the alert when it starts and repeats it while it stays active.
// When kind becomes null (for example, after acknowledgement), speech stops.
export default function useVoiceAlert({ enabled, language, kind, name, repeatMs = 15000 }) {
  const [note, setNote] = useState('');

  useEffect(() => {
    if (!enabled || !kind) {
      stopSpeaking();
      setNote('');
      return undefined;
    }

    let cancelled = false;

    const run = async () => {
      const result = await speakAlert(language, kind, name);
      if (!cancelled) setNote(voiceNote(result, language));
    };

    run();
    const timer = setInterval(run, repeatMs);

    return () => {
      cancelled = true;
      clearInterval(timer);
      stopSpeaking();
    };
  }, [enabled, language, kind, name, repeatMs]);

  return note;
}