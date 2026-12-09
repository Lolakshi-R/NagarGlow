window.NagarGlowGPS = {
  detectLocation(latInputId, lngInputId, statusElId, onDetected) {
    const latInput = document.getElementById(latInputId);
    const lngInput = document.getElementById(lngInputId);
    const statusEl = document.getElementById(statusElId);

    if (!navigator.geolocation) {
      if (statusEl) statusEl.textContent = "Geolocation is not supported by your browser.";
      return;
    }

    if (statusEl) statusEl.textContent = "Acquiring GPS coordinates...";

    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const lat = pos.coords.latitude.toFixed(6);
        const lng = pos.coords.longitude.toFixed(6);
        if (latInput) latInput.value = lat;
        if (lngInput) lngInput.value = lng;
        if (statusEl) {
          statusEl.textContent = `Pinned GPS: ${lat}, ${lng} (±${Math.round(pos.coords.accuracy)}m)`;
        }
        if (typeof onDetected === "function") {
          onDetected(parseFloat(lat), parseFloat(lng));
        }
      },
      (err) => {
        if (statusEl) {
          statusEl.textContent = `Could not detect GPS (${err.message}). Click on the map or enter manually.`;
        }
      },
      { enableHighAccuracy: true, timeout: 10000 }
    );
  }
};
