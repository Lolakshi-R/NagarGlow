window.NagarGlowMap = {
  initPicker(containerId, latInputId, lngInputId, initialLat = 28.6139, initialLng = 77.2090) {
    const container = document.getElementById(containerId);
    if (!container || typeof L === "undefined") {
      if (container) {
        container.innerHTML = `<div class="empty-state">Map library offline. Enter latitude & longitude manually or use GPS detect.</div>`;
      }
      return null;
    }

    const latInput = document.getElementById(latInputId);
    const lngInput = document.getElementById(lngInputId);
    const startLat = parseFloat(latInput?.value) || initialLat;
    const startLng = parseFloat(lngInput?.value) || initialLng;

    const map = L.map(containerId).setView([startLat, startLng], 13);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: "&copy; OpenStreetMap contributors"
    }).addTo(map);

    let marker = L.marker([startLat, startLng], { draggable: true }).addTo(map);

    const syncInputs = (lat, lng) => {
      if (latInput) latInput.value = lat.toFixed(6);
      if (lngInput) lngInput.value = lng.toFixed(6);
    };

    marker.on("dragend", (e) => {
      const pos = e.target.getLatLng();
      syncInputs(pos.lat, pos.lng);
    });

    map.on("click", (e) => {
      marker.setLatLng(e.latlng);
      syncInputs(e.latlng.lat, e.latlng.lng);
    });

    return {
      map,
      setPoint(lat, lng) {
        marker.setLatLng([lat, lng]);
        map.setView([lat, lng], 15);
        syncInputs(lat, lng);
      }
    };
  },

  initSinglePin(containerId, lat, lng, label) {
    const container = document.getElementById(containerId);
    if (!container || !lat || !lng) return;
    if (typeof L === "undefined") {
      container.innerHTML = `<div class="empty-state">Coordinates: ${lat}, ${lng}</div>`;
      return;
    }
    const map = L.map(containerId).setView([lat, lng], 15);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: "&copy; OpenStreetMap contributors"
    }).addTo(map);
    L.marker([lat, lng]).addTo(map).bindPopup(label || "Complaint Location").openPopup();
  },

  initLiveMap(containerId, complaints = [], workers = [], poles = []) {
    const container = document.getElementById(containerId);
    if (!container || typeof L === "undefined") {
      if (container) {
        container.innerHTML = `<div class="empty-state">Interactive map tiles unavailable offline. ${complaints.length} complaints &amp; ${poles.length} smart poles loaded.</div>`;
      }
      return null;
    }

    const map = L.map(containerId).setView([28.6139, 77.2090], 12);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: "&copy; OpenStreetMap contributors"
    }).addTo(map);

    const statusColors = {
      pending: "#f59e0b",
      assigned: "#2563eb",
      in_progress: "#7c3aed",
      resolved: "#16a34a",
      rejected: "#dc2626"
    };

    const poleColors = {
      operational: "#10b981",
      maintenance: "#f59e0b",
      faulty: "#ef4444"
    };

    const complaintLayer = L.layerGroup().addTo(map);
    const poleLayer = L.layerGroup().addTo(map);
    const workerLayer = L.layerGroup().addTo(map);
    const bounds = [];

    poles.forEach((p) => {
      if (p.latitude && p.longitude) {
        const color = poleColors[p.status] || "#10b981";
        const marker = L.circleMarker([p.latitude, p.longitude], {
          radius: 6,
          fillColor: color,
          color: "#0b1f3a",
          weight: 1.5,
          fillOpacity: 0.85
        }).addTo(poleLayer);
        marker.bindPopup(
          `<strong>Smart Pole ${p.pole_code}</strong> (${p.status.toUpperCase()})<br>${p.lamp_type} &bull; ${p.wattage}W<br>${p.location_name}<br>Sponsor: <b>${p.csr_partner}</b>`
        );
        bounds.push([p.latitude, p.longitude]);
      }
    });

    complaints.forEach((c) => {
      if (c.latitude && c.longitude) {
        const color = statusColors[c.status] || "#f59e0b";
        const marker = L.circleMarker([c.latitude, c.longitude], {
          radius: 9,
          fillColor: color,
          color: "#ffffff",
          weight: 2,
          fillOpacity: 0.94
        }).addTo(complaintLayer);
        marker.bindPopup(
          `<strong>${c.ticket_id}</strong><br>${c.title}<br>Status: <b>${c.status}</b> | Priority: <b>${c.priority}</b><br>SLA: <b>${c.sla_status || "On Track"}</b> | Confirmations: <b>${c.upvotes || 1}</b><br>${c.address}<br><a href="/admin/complaints/${c.id}">Open Docket</a>`
        );
        bounds.push([c.latitude, c.longitude]);
      }
    });

    workers.forEach((w) => {
      if (w.latitude && w.longitude) {
        const marker = L.circleMarker([w.latitude, w.longitude], {
          radius: 7,
          fillColor: w.is_available ? "#0d9488" : "#64748b",
          color: "#0f172a",
          weight: 2,
          fillOpacity: 0.92
        }).addTo(workerLayer);
        marker.bindPopup(
          `<strong>Technician: ${w.name}</strong><br>${w.specialization || "Lighting"}<br>Status: ${w.is_available ? "Available" : "Busy"}`
        );
        bounds.push([w.latitude, w.longitude]);
      }
    });

    if (bounds.length > 0) {
      map.fitBounds(bounds, { padding: [30, 30] });
    }

    return { map, complaintLayer, poleLayer, workerLayer };
  }
};
