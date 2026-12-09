document.addEventListener("DOMContentLoaded", () => {
  const fileInput = document.getElementById("repairPhotoInput");
  const previewImg = document.getElementById("repairPhotoPreview");
  if (fileInput && previewImg) {
    fileInput.addEventListener("change", () => {
      const file = fileInput.files && fileInput.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = (e) => {
        previewImg.src = e.target.result;
        previewImg.style.display = "block";
      };
      reader.readAsDataURL(file);
    });
  }
});
