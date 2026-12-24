const roots = new WeakMap();

function setupCanvas(canvas) {
  const ratio = window.devicePixelRatio || 1;
  const width = canvas.clientWidth || 320;
  const height = canvas.clientHeight || 180;
  canvas.width = Math.round(width * ratio);
  canvas.height = Math.round(height * ratio);
  const ctx = canvas.getContext("2d");
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
  ctx.lineWidth = 2.6;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  ctx.strokeStyle = "#0B3D91";
  return ctx;
}

function pointFromEvent(canvas, event) {
  const rect = canvas.getBoundingClientRect();
  return {
    x: event.clientX - rect.left,
    y: event.clientY - rect.top,
  };
}

function isBlank(canvas) {
  const ctx = canvas.getContext("2d");
  const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height).data;
  for (let index = 3; index < pixels.length; index += 16) {
    if (pixels[index] !== 0) return false;
  }
  return true;
}

function drawExisting(ctx, canvas, source) {
  if (!source) return;
  const image = new Image();
  image.onload = () => {
    ctx.clearRect(0, 0, canvas.clientWidth, canvas.clientHeight);
    ctx.drawImage(image, 0, 0, canvas.clientWidth, canvas.clientHeight);
  };
  image.src = source;
}

export default function (component) {
  const { parentElement, data, setTriggerValue } = component;
  const canvas = parentElement.querySelector("#sig-canvas");
  const clearButton = parentElement.querySelector("#sig-clear");
  const approveButton = parentElement.querySelector("#sig-approve");
  const status = parentElement.querySelector("#sig-status");
  if (!canvas || !clearButton || !approveButton) return;

  let state = roots.get(parentElement);
  if (!state || state.canvas !== canvas) {
    const ctx = setupCanvas(canvas);
    state = { ctx, canvas, dirty: false, lastExisting: "" };
    roots.set(parentElement, state);

    canvas.onpointerdown = (event) => {
      canvas.setPointerCapture(event.pointerId);
      const point = pointFromEvent(canvas, event);
      state.ctx.beginPath();
      state.ctx.moveTo(point.x, point.y);
      state.drawing = true;
      state.dirty = true;
      status.textContent = "";
    };
    canvas.onpointermove = (event) => {
      if (!state.drawing) return;
      const point = pointFromEvent(canvas, event);
      state.ctx.lineTo(point.x, point.y);
      state.ctx.stroke();
    };
    const stop = () => {
      state.drawing = false;
    };
    canvas.onpointerup = stop;
    canvas.onpointercancel = stop;

    clearButton.onclick = () => {
      state.ctx.clearRect(0, 0, canvas.clientWidth, canvas.clientHeight);
      state.dirty = true;
      status.textContent = "تم مسح التوقيع.";
    };
    approveButton.onclick = () => {
      if (isBlank(canvas)) {
        status.textContent = "وقّع أولاً ثم اعتمد التوقيع.";
        return;
      }
      const png = canvas.toDataURL("image/png");
      status.textContent = "تم اعتماد التوقيع.";
      setTriggerValue("approved", png);
    };
  }

  const existing = (data && data.existing) || "";
  if (existing && existing !== state.lastExisting && !state.dirty) {
    drawExisting(state.ctx, canvas, existing);
    state.lastExisting = existing;
  }

  return () => {
    roots.delete(parentElement);
  };
}
