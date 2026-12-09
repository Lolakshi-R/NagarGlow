document.addEventListener("DOMContentLoaded", () => {
  const bellBtn = document.getElementById("notifBellBtn");
  const panel = document.getElementById("notifPanel");
  const listEl = document.getElementById("notifList");
  const countBadge = document.getElementById("notifCountBadge");
  const markAllBtn = document.getElementById("markAllReadBtn");

  if (!bellBtn || !panel) return;

  async function loadNotifications() {
    try {
      const res = await fetch("/api/notifications");
      if (!res.ok) return;
      const data = await res.json();
      updateBadge(data.unread_count);
      renderList(data.notifications);
    } catch (err) {
      console.error("Notification fetch error:", err);
    }
  }

  function updateBadge(count) {
    if (!countBadge) return;
    countBadge.textContent = count;
    countBadge.style.display = count > 0 ? "inline-flex" : "none";
  }

  function renderList(items) {
    if (!listEl) return;
    if (!items || items.length === 0) {
      listEl.innerHTML = `<div class="notif-item text-muted">No notifications yet.</div>`;
      return;
    }
    listEl.innerHTML = items
      .map(
        (n) => `
      <div class="notif-item ${n.is_read ? "" : "unread"}" data-notif-id="${n.id}">
        <div class="notif-item-title">${n.title}</div>
        <div>${n.message}</div>
        <div class="notif-item-time">${n.created_at}</div>
      </div>`
      )
      .join("");

    listEl.querySelectorAll(".notif-item[data-notif-id]").forEach((item) => {
      item.addEventListener("click", async () => {
        const id = item.getAttribute("data-notif-id");
        const res = await fetch(`/api/notifications/${id}/read`, { method: "POST" });
        if (res.ok) {
          const d = await res.json();
          item.classList.remove("unread");
          updateBadge(d.unread_count);
        }
      });
    });
  }

  bellBtn.addEventListener("click", (e) => {
    e.stopPropagation();
    panel.classList.toggle("open");
    if (panel.classList.contains("open")) {
      loadNotifications();
    }
  });

  if (markAllBtn) {
    markAllBtn.addEventListener("click", async (e) => {
      e.stopPropagation();
      const res = await fetch("/api/notifications/read-all", { method: "POST" });
      if (res.ok) {
        updateBadge(0);
        loadNotifications();
      }
    });
  }

  document.addEventListener("click", (e) => {
    if (!panel.contains(e.target) && e.target !== bellBtn) {
      panel.classList.remove("open");
    }
  });
});
