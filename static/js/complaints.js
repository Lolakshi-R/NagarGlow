document.addEventListener("DOMContentLoaded", () => {
  const quickSearch = document.getElementById("quickComplaintSearch");
  const rows = document.querySelectorAll("[data-complaint-row]");
  if (quickSearch && rows.length > 0) {
    quickSearch.addEventListener("input", () => {
      const q = quickSearch.value.trim().toLowerCase();
      rows.forEach((row) => {
        const text = row.textContent.toLowerCase();
        row.style.display = text.includes(q) ? "" : "none";
      });
    });
  }
});
