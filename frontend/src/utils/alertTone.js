// Two short notes. Browsers allow sound only after the user has clicked
// something on the page, so this does nothing until then.
export function playAlertTone() {
  try {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();

    [880, 660].forEach((frequency, index) => {
      const start = ctx.currentTime + index * 0.35;
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();

      osc.frequency.value = frequency;
      gain.gain.value = 0.15;
      osc.connect(gain).connect(ctx.destination);
      osc.start(start);
      osc.stop(start + 0.3);
    });
  } catch {
    // Sound is optional; the on-screen alert still shows
  }
}