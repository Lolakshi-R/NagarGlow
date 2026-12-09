window.NagarGlowCamera = {
  stream: null,

  init({ startBtnId, captureBtnId, stopBtnId, videoId, canvasId, hiddenInputId, previewImgId }) {
    const startBtn = document.getElementById(startBtnId);
    const captureBtn = document.getElementById(captureBtnId);
    const stopBtn = document.getElementById(stopBtnId);
    const video = document.getElementById(videoId);
    const canvas = document.getElementById(canvasId);
    const hiddenInput = document.getElementById(hiddenInputId);
    const previewImg = document.getElementById(previewImgId);

    if (!startBtn || !video) return;

    startBtn.addEventListener("click", async () => {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        alert("Camera API is not supported in this browser. Please upload a photo file instead.");
        return;
      }
      try {
        this.stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: "environment" },
          audio: false
        });
        video.srcObject = this.stream;
        video.style.display = "block";
        if (captureBtn) captureBtn.disabled = false;
        if (stopBtn) stopBtn.disabled = false;
      } catch (err) {
        alert("Unable to access camera: " + err.message);
      }
    });

    if (captureBtn && canvas) {
      captureBtn.addEventListener("click", () => {
        if (!video.videoWidth) return;
        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;
        canvas.getContext("2d").drawImage(video, 0, 0);
        const dataUrl = canvas.toDataURL("image/jpeg", 0.85);
        if (hiddenInput) hiddenInput.value = dataUrl;
        if (previewImg) {
          previewImg.src = dataUrl;
          previewImg.style.display = "block";
        }
        this.stop(video, captureBtn, stopBtn);
      });
    }

    if (stopBtn) {
      stopBtn.addEventListener("click", () => this.stop(video, captureBtn, stopBtn));
    }
  },

  stop(video, captureBtn, stopBtn) {
    if (this.stream) {
      this.stream.getTracks().forEach((track) => track.stop());
      this.stream = null;
    }
    if (video) video.style.display = "none";
    if (captureBtn) captureBtn.disabled = true;
    if (stopBtn) stopBtn.disabled = true;
  }
};
