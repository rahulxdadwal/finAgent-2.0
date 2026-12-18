function distribution(mc) {
  const paths = mc.simulated_paths.map((path) =>
    path.map((price) => price / mc.initial_price - 1),
  );
  const terminal = paths.map((path) => path.at(-1)).sort((a, b) => a - b);
  const vol = Math.max(
    0.01,
    Math.abs(terminal[10]) / 2.6,
    Math.abs(terminal[990]) / 2.6,
  );
  const mu = 0;
  const days = Array.from({ length: 60 }, (_, j) => {
    let sample = paths.map((a) => a[j + 1]).sort((a, b) => a - b);
    let t = (j + 1) / 60,
      band = Math.max(0.003 * vol, 0.047 * (sample[840] - sample[160]));
    const bins = new Float32Array(321);
    for (let v of sample) {
      let x = ((v - mu * t) / (vol * 3)) * 160 + 160,
        bw = (band * 160) / (vol * 3);
      for (
        let k = Math.max(0, Math.floor(x - bw * 3));
        k <= Math.min(320, x + bw * 3);
        k++
      )
        bins[k] += Math.exp(-0.5 * ((k - x) / bw) ** 2);
    }
    let peak = Math.max(...bins);
    return { sample, bins: bins.map((v) => v / peak) };
  });
  return { paths, days, mu, vol };
}
function terrain(canvas, data, selected, mode, accent) {
  let W = canvas.clientWidth,
    H = canvas.clientHeight;
  if (!W || !H) return;
  const ratio = Math.min(2, Math.max(1.5, window.devicePixelRatio));
  if (
    canvas.width !== Math.round(W * ratio) ||
    canvas.height !== Math.round(H * ratio)
  ) {
    canvas.width = Math.round(W * ratio);
    canvas.height = Math.round(H * ratio);
  }
  let c = canvas.getContext("2d");
  c.setTransform(ratio, 0, 0, ratio, 0, 0);
  c.clearRect(0, 0, W, H);
  let { paths, days, vol, mu } = data;
  let seed = 4567,
    rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647,
    mobile = W < 540;
  const line = (pts, color, width = 1, dash = []) => {
    c.beginPath();
    for (let p of pts) c.lineTo(...p);
    c.strokeStyle = color;
    c.lineWidth = width;
    c.setLineDash(dash);
    c.stroke();
    c.setLineDash([]);
  };
  const label = (txt, [x, y], color, align = "center") => {
    c.font = (mobile ? 10 : 12) + "px Inter";
    c.textAlign = align;
    c.fillStyle = color;
    c.fillText(txt, x, y);
  };
  const dot = ([x, y], size, color) => {
    c.fillStyle = color;
    c.fillRect(x - size / 2, y - size / 2, size, size);
  };
  let proj = (x, t, h = 0) => [
    (0.275 - 0.245 * t + 0.694 * x) * W,
    (0.36 + 0.307 * t + 0.225 * x - h * 0.399) * H,
  ];
  const light = document.documentElement.dataset.accent === "ice";
  let ink = getComputedStyle(canvas).getPropertyValue("--soft").trim(),
    grid = light ? "rgba(30,52,87,.24)" : "rgba(150,191,255,.20)";
  if (mode === "paths") {
    let pt = (x, y) => [
      8 + x * (W - 61),
      H * (0.52 - (0.47 * y) / (vol * 3.3)),
    ];
    for (let k = -2; k <= 2; k++) {
      let a = pt(0, k * vol),
        b = pt(1, k * vol);
      line([a, b], grid, 1, [2, 4]);
      label(percent(k * vol), [b[0] + 9, b[1] + 4], ink, "left");
    }
    c.save();
    c.beginPath();
    c.rect(0, 18, W - 49, H - 37);
    c.clip();
    c.globalCompositeOperation = "lighter";
    for (let j = 0; j < paths.length; j++) {
      const pts = paths[j].slice(0, selected + 1).map((v, k) => pt(k / 60, v));
      line(pts, "rgba(30,99,227,.041)", 0.62);
    }
    c.restore();
    for (let [j, q] of [
      [50, 0.6],
      [500, 1],
      [950, 0.6],
    ])
      line(
        [
          pt(0, 0),
          ...days
            .slice(0, selected)
            .map((d, i) =>
              pt(
                (i + 1) / 60,
                j === 500 ? (d.sample[499] + d.sample[500]) / 2 : d.sample[j],
              ),
            ),
        ],
        (light ? "rgba(8,27,93," : "rgba(190,239,255,") + q + ")",
        j === 500 ? 2 : 1,
      );
    return;
  }
  for (let j = 0; j <= 10; j++)
    line([proj(j / 10, 0), proj(j / 10, 1)], grid, 0.65, [2, 4]);
  for (let j = 0; j <= 6; j++)
    line([proj(0, j / 6), proj(1, j / 6)], grid, 0.65, [2, 4]);
  const pts = [];
  for (let j = 0; j < 60; j++) {
    const t = (j + 1) / 60,
      d = days[j],
      xs = Array.from(d.bins, (v, k) =>
        proj(
          k / 320 + (mu * t) / (vol * 6),
          t,
          v * (0.91 + 0.09 * Math.sin(t * Math.PI)),
        ),
      );
    pts.push(xs);
  }
  for (let j = 0; j < 60; j++) {
    const t = (j + 1) / 60,
      active = selected === j + 1,
      xs = pts[j],
      faded = j >= selected;
    const fill = c.createLinearGradient(
      0,
      (0.07 + 0.307 * t) * H,
      0,
      (0.487 + 0.307 * t) * H,
    );
    fill.addColorStop(0, "#336ea5");
    fill.addColorStop(0.4, "#0b4291");
    fill.addColorStop(0.8, light ? "#254fb7" : "#071e48");
    fill.addColorStop(1, light ? "#8dafeb" : "#071123");
    c.globalAlpha = faded ? 0.12 : 1;
    c.beginPath();
    for (let k = 0; k <= 320; k++) c.lineTo(...xs[k]);
    c.closePath();
    c.fillStyle = fill;
    c.fill();
    let grad = c.createLinearGradient(
      0,
      (0.078 + 0.307 * t) * H,
      0,
      (0.48 + 0.307 * t) * H,
    );
    grad.addColorStop(0, "#eafcff");
    grad.addColorStop(0.21, "#86e0ff");
    grad.addColorStop(0.45, "#408eff");
    grad.addColorStop(0.83, "#2359dd");
    grad.addColorStop(1, light ? "#4f7fc5" : "#123678");
    if (!faded) {
      c.save();
      c.globalCompositeOperation = "lighter";
      for (let k = 0; k < 320; k++) {
        let [x, y] = xs[k],
          h = days[j].bins[k];
        if (h > 0.016 && rand() > 0.23) {
          let len = (0.02 + 0.11 * rand()) * H * h;
          c.fillStyle = "rgba(24,94,218,.19)";
          c.fillRect(x, y, 0.66, len);
        }
      }
      c.restore();
    }
    if (active) {
      c.shadowColor = "#4eaeff";
      c.shadowBlur = 13;
      line(xs, "#bdeeff", 1.85);
      c.shadowBlur = 0;
    } else line(xs, grad, 0.85);
    c.globalCompositeOperation = "lighter";
    for (let k = 0; k < 320; k++) {
      let [x, y] = xs[k],
        h = days[j].bins[k];
      for (let l = 0; l < 3; l++) {
        let o = rand(),
          z = rand();
        if (z < h + 0.06)
          dot(
            [x + rand() * 4, y - o ** 5 * H * 0.075 * rand()],
            rand() * 1.28 + 0.3,
            "rgba(107,185,255," + (0.25 + rand() * 0.66) + ")",
          );
      }
    }
    c.globalCompositeOperation = "source-over";
    c.globalAlpha = 1;
  }
  for (let k = -2; k <= 2; k++) {
    let x = 0.5 + k / 6,
      p = proj(x, 1);
    label(
      (k > 0 ? "+" : "") + +(100 * k * vol).toFixed(1) + "%",
      [p[0] - 7, p[1] + 19],
      ink,
    );
  }
  for (let j = 0; j < 4; j++) {
    let p = proj(1 + (mu * (1 - j / 4)) / (vol * 6), 1 - j / 4);
    label(60 - j * 15 + "d", [p[0] + 8, p[1] + 5], ink, "left");
  }
  const d = days[selected - 1],
    t = selected / 60,
    median = (d.sample[499] + d.sample[500]) / 2,
    idx = Math.round(160 + ((median - mu * t) * 160) / (vol * 3)),
    p = pts[selected - 1][idx];
  const tx = mobile ? W * 0.285 : W * 0.245,
    ty = H * 0.205;
  line([p, [tx + 34, ty], [tx, ty]], accent, 1.3);
  c.fillStyle = accent;
  c.beginPath();
  c.arc(...p, 3.7, 0, 7);
  c.fill();
  label("Day " + selected + " median", [tx - 9, ty - 4], ink, "right");
  label(percent(median), [tx - 9, ty + 14], accent, "right");
}
