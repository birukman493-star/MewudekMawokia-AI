import { getSpeechAudio } from '../services/api';

// On-screen text, always shown in the chosen language (includes the name)
const TEXT = {
  Amharic: {
    fall: (name) => ({ title: `የመውደቅ ማንቂያ — ${name}`, sub: 'አሁኑኑ ያረጋግጡ' }),
    request: (name) => ({ title: `${name} እርዳታ እየጠየቀ ነው`, sub: 'አሁኑኑ ምላሽ ይስጡ' }),
  },
  'Afaan Oromo': {
    fall: (name) => ({ title: `Akkaataa kufaa — ${name}`, sub: 'Amma ilaali' }),
    request: (name) => ({ title: `${name} gargaarsa gaafachaa jira`, sub: 'Amma deebii kenni' }),
  },
  English: {
    fall: (name) => ({ title: `Fall detected — ${name}`, sub: 'Check on them now' }),
    request: (name) => ({ title: `${name} is asking for assistance`, sub: 'Respond now' }),
  },
};

export function alertText(language, kind, name) {
  const set = TEXT[language] || TEXT.English;
  return set[kind](name || 'Patient');
}

export function isEthiopic(language) {
  return language === 'Amharic';
}

let currentAudio = null;
let currentUrl = null;

export function stopSpeaking() {
  if (currentAudio) {
    currentAudio.pause();
    currentAudio = null;
  }
  if (currentUrl) {
    URL.revokeObjectURL(currentUrl);
    currentUrl = null;
  }
  if ('speechSynthesis' in window) window.speechSynthesis.cancel();
}

// English uses the browser's built-in voice, which Windows includes
function speakEnglish(kind, name) {
  if (!('speechSynthesis' in window)) {
    return { spoken: false, fallback: false };
  }
  const text = alertText('English', kind, name);
  const utterance = new SpeechSynthesisUtterance(`${text.title}. ${text.sub}`);
  utterance.lang = 'en-US';
  utterance.rate = 0.95;
  window.speechSynthesis.cancel();
  window.speechSynthesis.speak(utterance);
  return { spoken: true, fallback: false };
}

// Amharic and Afaan Oromo use the offline model on the server.
// If it isn't ready, the alert falls back to English and says why.
export async function speakAlert(language, kind, name) {
  if (language === 'English') return speakEnglish(kind, name);

  try {
    const blob = await getSpeechAudio(language, kind);
    stopSpeaking();
    currentUrl = URL.createObjectURL(blob);
    currentAudio = new Audio(currentUrl);
    await currentAudio.play();
    return { spoken: true, fallback: false };
  } catch (error) {
    const english = speakEnglish(kind, name);
    return { ...english, fallback: true, reason: error.message };
  }
}

export function voiceNote(result, language) {
  if (!result.spoken) {
    return 'Spoken alerts are not supported in this browser. The text is still shown on screen.';
  }
  if (result.fallback) {
    return `${language} voice is not ready (${result.reason}). Spoken in English for now.`;
  }
  return '';
}