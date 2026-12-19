import { useEffect, useState } from 'react';
import './PoseTelemetryStage.css';

const CAPTIONS = [
  'A webcam watches the room. No wearables, no extra cameras.',
  'Pose landmarks measure posture, joint angles and movement direction.',
  'A fall is confirmed only after sustained lying, to reduce false alarms.',
  'Caregivers are alerted in seconds, while video stays on the device.',
];

const PARTICLES = Array.from({ length: 16 }, (_, i) => ({
  id: i,
  left: (i * 37) % 100,
  top: (i * 53) % 100,
  size: 2 + (i % 3),
  delay: ((i * 0.7) % 5).toFixed(1),
}));

export default function PoseTelemetryStage() {
  const [step, setStep] = useState(0);
  const [telemetry, setTelemetry] = useState({ trunk: 6.4, fps: 29.4, latency: 29 });

  useEffect(() => {
    const timer = setInterval(() => setStep((s) => (s + 1) % CAPTIONS.length), 4000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    const timer = setInterval(() => {
      setTelemetry({
        trunk: Number((5.6 + Math.random() * 1.4).toFixed(1)),
        fps: Number((28.8 + Math.random() * 1.2).toFixed(1)),
        latency: Math.round(24 + Math.random() * 10),
      });
    }, 1400);
    return () => clearInterval(timer);
  }, []);

  return (
    <figure className="pose-stage" aria-label="Animated preview of SafeMotion AI pose tracking">
      <div className="pose-aura" />

      <div className="pose-particles" aria-hidden="true">
        {PARTICLES.map((p) => (
          <span
            key={p.id}
            style={{
              left: `${p.left}%`,
              top: `${p.top}%`,
              width: p.size,
              height: p.size,
              animationDelay: `${p.delay}s`,
            }}
          />
        ))}
      </div>

      <div className="pose-chip pose-chip-label">Pose Telemetry Stage</div>

      <div className="pose-chip pose-chip-status">
        <span className="pose-live-dot" />
        WebSocket: <span className="pose-ok">Connected</span>
        <span className="pose-latency">{telemetry.latency}ms</span>
      </div>

      <div className="pose-orb">
        <div className="pose-ring pose-ring-dash" />
        <div className="pose-ring pose-ring-outer" />
        <div className="pose-ring pose-ring-inner" />

        <div className="pose-floor" aria-hidden="true" />

        <div className="pose-scan-clip" aria-hidden="true">
          <div className="pose-scan" />
        </div>

        <svg className="pose-figure" viewBox="0 0 200 300" aria-hidden="true">
          <g className="pose-bob">
            <g className="pose-torso">
              <path
                className="pose-torso-shape"
                d="M78,80 Q100,73 122,80 L128,158 Q100,170 72,158 Z"
              />
            </g>

            <circle className="pose-head" cx="100" cy="46" r="17" />
            <line className="pose-seg pose-neck" x1="100" y1="63" x2="100" y2="78" />

            {/* Left arm */}
            <g className="pose-limb pose-arm-l" style={{ '--ox': '80px', '--oy': '84px' }}>
              <line className="pose-seg pose-upper" x1="80" y1="84" x2="66" y2="130" />
              <g className="pose-limb pose-forearm" style={{ '--ox': '66px', '--oy': '130px' }}>
                <line className="pose-seg pose-lower" x1="66" y1="130" x2="60" y2="170" />
                <circle className="pose-hand" cx="60" cy="173" r="4.5" />
              </g>
              <circle className="pose-joint" cx="66" cy="130" r="3.5" />
            </g>

            {/* Right arm */}
            <g className="pose-limb pose-arm-r" style={{ '--ox': '120px', '--oy': '84px' }}>
              <line className="pose-seg pose-upper" x1="120" y1="84" x2="134" y2="130" />
              <g className="pose-limb pose-forearm" style={{ '--ox': '134px', '--oy': '130px' }}>
                <line className="pose-seg pose-lower" x1="134" y1="130" x2="140" y2="170" />
                <circle className="pose-hand" cx="140" cy="173" r="4.5" />
              </g>
              <circle className="pose-joint" cx="134" cy="130" r="3.5" />
            </g>

            {/* Left leg */}
            <g className="pose-limb pose-leg-l" style={{ '--ox': '90px', '--oy': '160px' }}>
              <line className="pose-seg pose-thigh" x1="90" y1="160" x2="88" y2="225" />
              <g className="pose-limb pose-shin" style={{ '--ox': '88px', '--oy': '225px' }}>
                <line className="pose-seg pose-calf" x1="88" y1="225" x2="86" y2="284" />
                <path className="pose-foot" d="M86,284 L76,289" />
              </g>
              <circle className="pose-joint" cx="88" cy="225" r="3.5" />
            </g>

            {/* Right leg */}
            <g className="pose-limb pose-leg-r" style={{ '--ox': '110px', '--oy': '160px' }}>
              <line className="pose-seg pose-thigh" x1="110" y1="160" x2="112" y2="225" />
              <g className="pose-limb pose-shin" style={{ '--ox': '112px', '--oy': '225px' }}>
                <line className="pose-seg pose-calf" x1="112" y1="225" x2="114" y2="284" />
                <path className="pose-foot" d="M114,284 L124,289" />
              </g>
              <circle className="pose-joint" cx="112" cy="225" r="3.5" />
            </g>

            <circle className="pose-joint" cx="100" cy="82" r="3" />
            <circle className="pose-joint" cx="100" cy="160" r="3.5" />
          </g>
        </svg>

        <div className="pose-card">
          <p className="pose-card-label">Motion direction:</p>
          <p className="pose-card-value">MOVING_FORWARD</p>
          <div className="pose-arrow" aria-hidden="true">
            <span className="pose-arrow-bar" />
            <span className="pose-chev" />
            <span className="pose-chev" />
            <span className="pose-chev" />
          </div>
          <div className="pose-metrics">
            <p>
              Trunk: <b key={`t${telemetry.trunk}`} className="pose-tick">{telemetry.trunk}°</b>
            </p>
            <p>
              FPS: <b key={`f${telemetry.fps}`} className="pose-tick">{telemetry.fps}</b>
            </p>
            <p className="pose-muted">No Wearables Required</p>
          </div>
        </div>
      </div>

      <div className="pose-foot">
        <p key={step} className="pose-caption">{CAPTIONS[step]}</p>
        <div className="pose-dots">
          {CAPTIONS.map((_, i) => (
            <span key={i} className={i === step ? 'on' : ''} />
          ))}
        </div>
      </div>
    </figure>
  );
}