import { alertText, isEthiopic } from '../utils/voiceAlert';

// Shows the alert on screen in the chosen language.
// Works without any voice installed.
export default function AlertBanner({ language, kind, name }) {
  if (!kind) return null;

  const text = alertText(language, kind, name);
  const am = isEthiopic(language);

  return (
    <div className="live-alert" role="alert" lang={am ? 'am' : undefined}>
      <span className="dot alert" />
      <div>
        <strong className={`live-alert-title ${am ? 'am-font' : ''}`}>{text.title}</strong>
        <p className={`live-alert-sub ${am ? 'am-font' : ''}`}>{text.sub}</p>
      </div>
    </div>
  );
}