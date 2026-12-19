// Asks the browser for the current position. Resolves to null if the user
// refuses, the browser can't, or it takes longer than the timeout.
// The reason is printed to the browser console (F12 or Ctrl+Shift+J).
export function getCurrentPosition(timeoutMs = 20000) {
  return new Promise((resolve) => {
    if (!navigator.geolocation) {
      console.warn(
        'Location: this browser or address does not allow location. ' +
        'Use http://localhost:5173 instead of an IP address.'
      );
      resolve(null);
      return;
    }

    navigator.geolocation.getCurrentPosition(
      (pos) =>
        resolve({
          latitude: pos.coords.latitude,
          longitude: pos.coords.longitude,
        }),
      (err) => {
        const reasons = {
          1: 'permission denied (click the lock icon in the address bar and allow Location)',
          2: 'position unavailable (check Windows Location settings)',
          3: 'timed out (try again and click Allow quickly)',
        };
        console.warn(`Location not shared: ${reasons[err.code] || err.message}`);
        resolve(null);
      },
      { enableHighAccuracy: false, timeout: timeoutMs, maximumAge: 300000 }
    );
  });
}

export function mapLink(latitude, longitude) {
  return `https://www.google.com/maps?q=${latitude},${longitude}`;
}

// Example output: "Home · Bedroom · 9.03000, 38.74000"
export function locationText(place, latitude, longitude) {
  const parts = [];
  if (place) parts.push(place);
  if (latitude != null && longitude != null) {
    parts.push(`${Number(latitude).toFixed(5)}, ${Number(longitude).toFixed(5)}`);
  }
  return parts.join(' · ') || 'Location not shared';
}