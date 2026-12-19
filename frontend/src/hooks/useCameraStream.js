import { useEffect, useRef, useState } from 'react';
import { streamPreviewFrames } from '../services/api';

const RETRY_MS = 1500;

// Keeps the live camera view running while `enabled` is true.
// Returns the newest frame as a local image URL, plus connection status.
export default function useCameraStream(enabled) {
  const [frameUrl, setFrameUrl] = useState('');
  const [connected, setConnected] = useState(false);
  const [error, setError] = useState('');
  const urlRef = useRef('');

  useEffect(() => {
    if (!enabled) {
      setConnected(false);
      setError('');
      setFrameUrl('');
      return undefined;
    }

    let stopped = false;
    const controller = new AbortController();

    const onFrame = (blob) => {
      const url = URL.createObjectURL(blob);
      if (urlRef.current) URL.revokeObjectURL(urlRef.current);
      urlRef.current = url;
      setFrameUrl(url);
      setConnected(true);
      setError('');
    };

    const run = async () => {
      while (!stopped) {
        try {
          await streamPreviewFrames(onFrame, controller.signal);
          // The server ended the stream (for example, monitoring stopped)
          setConnected(false);
        } catch (err) {
          if (stopped || err.name === 'AbortError') return;
          setConnected(false);
          setError(err.message);
        }
        if (stopped) return;
        // Reconnect after a short pause
        await new Promise((resolve) => setTimeout(resolve, RETRY_MS));
      }
    };

    run();

    return () => {
      stopped = true;
      controller.abort();
      if (urlRef.current) {
        URL.revokeObjectURL(urlRef.current);
        urlRef.current = '';
      }
    };
  }, [enabled]);

  return { frameUrl, connected, error };
}