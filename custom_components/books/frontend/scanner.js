// ISBN-Strichcode-Scanner: Kamera live oder Foto. Läuft komplett im Browser.
// Nutzt BarcodeDetector, wenn vorhanden, sonst ZXing (zxing.min.js, Apache-2.0).

let zxingPromise = null;

function loadZXing() {
  if (window.ZXing) return Promise.resolve(window.ZXing);
  if (!zxingPromise) {
    zxingPromise = new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = new URL("./zxing.min.js", import.meta.url).href;
      script.onload = () => resolve(window.ZXing);
      script.onerror = () => {
        zxingPromise = null;
        reject(new Error("Der Barcode-Leser konnte nicht geladen werden."));
      };
      document.head.appendChild(script);
    });
  }
  return zxingPromise;
}

// ISBN-13 (978/979) oder ISBN-10 mit gültiger Prüfziffer, sonst null.
export function isbnFromText(text) {
  const digits = String(text || "").replace(/[^0-9Xx]/g, "").toUpperCase();
  if (digits.length === 13 && /^97[89]\d{10}$/.test(digits)) {
    let sum = 0;
    for (let i = 0; i < 12; i++) sum += +digits[i] * (i % 2 ? 3 : 1);
    return (10 - (sum % 10)) % 10 === +digits[12] ? digits : null;
  }
  if (digits.length === 10 && /^\d{9}[\dX]$/.test(digits)) {
    let sum = 0;
    for (let i = 0; i < 9; i++) sum += +digits[i] * (10 - i);
    const check = (11 - (sum % 11)) % 11;
    return (check === 10 ? "X" : String(check)) === digits[9] ? digits : null;
  }
  return null;
}

export const liveScanAvailable = () =>
  Boolean(window.isSecureContext && navigator.mediaDevices?.getUserMedia);

let nativeDetector;
function getNativeDetector() {
  if (nativeDetector === undefined) {
    try {
      nativeDetector = "BarcodeDetector" in window
        ? new window.BarcodeDetector({ formats: ["ean_13", "ean_8", "upc_a"] })
        : null;
    } catch (_err) {
      nativeDetector = null;
    }
  }
  return nativeDetector;
}

async function decodeCanvas(canvas) {
  const native = getNativeDetector();
  if (native) {
    try {
      const found = await native.detect(canvas);
      for (const code of found) {
        const isbn = isbnFromText(code.rawValue);
        if (isbn) return isbn;
      }
    } catch (_err) {
      // Dann eben ZXing.
    }
  }
  const ZXing = await loadZXing();
  const hints = new Map();
  hints.set(ZXing.DecodeHintType.POSSIBLE_FORMATS, [ZXing.BarcodeFormat.EAN_13, ZXing.BarcodeFormat.EAN_8]);
  hints.set(ZXing.DecodeHintType.TRY_HARDER, true);
  const reader = new ZXing.MultiFormatReader();
  reader.setHints(hints);
  const source = new ZXing.HTMLCanvasElementLuminanceSource(canvas);
  for (const binarizer of [ZXing.HybridBinarizer, ZXing.GlobalHistogramBinarizer]) {
    try {
      const result = reader.decode(new ZXing.BinaryBitmap(new binarizer(source)));
      const isbn = isbnFromText(result.getText());
      if (isbn) return isbn;
    } catch (_err) {
      // nichts gefunden, nächster Versuch
    }
  }
  return null;
}

function drawScaled(source, width, height, maxSide, rotate = 0) {
  const scale = Math.min(1, maxSide / Math.max(width, height));
  const w = Math.max(1, Math.round(width * scale));
  const h = Math.max(1, Math.round(height * scale));
  const canvas = document.createElement("canvas");
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  if (rotate) {
    canvas.width = h;
    canvas.height = w;
    ctx.translate(h / 2, w / 2);
    ctx.rotate(rotate);
    ctx.drawImage(source, -w / 2, -h / 2, w, h);
  } else {
    canvas.width = w;
    canvas.height = h;
    ctx.drawImage(source, 0, 0, w, h);
  }
  return canvas;
}

// Foto (z. B. aus der Kamera-App) auswerten. Gibt eine ISBN oder null zurück.
export async function decodeFile(file) {
  const bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
  try {
    for (const side of [1600, 1000, 2400, 640]) {
      for (const rotate of [0, Math.PI / 2]) {
        const canvas = drawScaled(bitmap, bitmap.width, bitmap.height, side, rotate);
        const isbn = await decodeCanvas(canvas);
        if (isbn) return isbn;
      }
    }
    return null;
  } finally {
    bitmap.close?.();
  }
}

// Kamera live. onIsbn wird einmal mit der ISBN aufgerufen. Gibt { stop } zurück.
export async function startLive(video, onIsbn, onError) {
  const stream = await navigator.mediaDevices.getUserMedia({
    video: { facingMode: { ideal: "environment" }, width: { ideal: 1280 }, height: { ideal: 720 } },
    audio: false,
  });
  video.srcObject = stream;
  video.setAttribute("playsinline", "");
  video.muted = true;
  await video.play();

  let stopped = false;
  let busy = false;
  const stop = () => {
    stopped = true;
    clearInterval(timer);
    stream.getTracks().forEach((t) => t.stop());
    video.srcObject = null;
  };
  const tick = async () => {
    if (stopped || busy || video.readyState < 2 || !video.videoWidth) return;
    busy = true;
    try {
      const canvas = drawScaled(video, video.videoWidth, video.videoHeight, 960);
      const isbn = await decodeCanvas(canvas);
      if (isbn && !stopped) {
        stop();
        onIsbn(isbn);
      }
    } catch (err) {
      onError?.(err);
    } finally {
      busy = false;
    }
  };
  const timer = setInterval(tick, 200);
  return { stop };
}
