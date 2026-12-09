document.addEventListener("DOMContentLoaded", () => {
  const refreshBtn = document.getElementById("refreshMapBtn");
  if (refreshBtn && window.NagarGlowMap) {
    refreshBtn.addEventListener("click", async () => {
      try {
        const res = await fetch("/admin/api/map-data");
        if (!res.ok) return;
        const data = await res.json();
        const container = document.getElementById("liveMapContainer");
        if (container && container._leaflet_id) {
          window.location.reload();
        } else if (container) {
          window.NagarGlowMap.initLiveMap("liveMapContainer", data.complaints, data.workers);
        }
      } catch (err) {
        console.error("Failed to refresh live map:", err);
      }
    });
  }
});
