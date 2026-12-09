(function () {
  "use strict";

  var NS = "http://www.w3.org/2000/svg";

  function svgEl(parent, tag, attrs, text) {
    var node = document.createElementNS(NS, tag);
    Object.keys(attrs || {}).forEach(function (k) { node.setAttribute(k, attrs[k]); });
    if (text !== undefined) node.textContent = text;
    if (parent) parent.appendChild(node);
    return node;
  }

  function fmt(v, d) {
    return (v < 0 ? "−" : "") + Math.abs(v).toFixed(d === undefined ? 0 : d);
  }

  var tip = (function () {
    var el = document.createElement("div");
    el.className = "tip";
    el.setAttribute("role", "status");
    document.body.appendChild(el);
    function place(x, y) {
      var w = el.offsetWidth, h = el.offsetHeight, vw = window.innerWidth;
      var left = Math.min(Math.max(8, x + 14), vw - w - 8);
      var top = y - h - 12 < 8 ? y + 18 : y - h - 12;
      el.style.left = left + "px";
      el.style.top = top + "px";
    }
    return {
      show: function (html, e, target) {
        el.innerHTML = html;
        el.classList.add("on");
        if (e && e.clientX !== undefined && e.type !== "focus") place(e.clientX, e.clientY);
        else {
          var r = target.getBoundingClientRect();
          place(r.left + r.width / 2 - 14, r.top);
        }
      },
      hide: function () { el.classList.remove("on"); }
    };
  })();

  function hover(node, html) {
    function on(e) { tip.show(typeof html === "function" ? html() : html, e, node); }
    node.addEventListener("mouseenter", on);
    node.addEventListener("mousemove", on);
    node.addEventListener("focus", on);
    node.addEventListener("mouseleave", tip.hide);
    node.addEventListener("blur", tip.hide);
  }

  function initVideo(fig) {
    var video = fig.querySelector("video"), bar = fig.querySelector(".vbar i"), btn = fig.querySelector(".vbtn");
    var play = '<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2 1l9 5-9 5z" fill="currentColor"/></svg>';
    var pause = '<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2 1h3v10H2zM7 1h3v10H7z" fill="currentColor"/></svg>';
    function sync() {
      btn.innerHTML = video.paused ? play : pause;
      btn.setAttribute("aria-label", video.paused ? "Play video" : "Pause video");
    }
    function tick() {
      if (video.duration) bar.style.width = (100 * video.currentTime / video.duration) + "%";
      if (!video.paused) requestAnimationFrame(tick);
    }
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      video.removeAttribute("autoplay");
      video.pause();
    }
    video.addEventListener("play", function () { sync(); requestAnimationFrame(tick); });
    video.addEventListener("pause", sync);
    video.addEventListener("timeupdate", tick);
    btn.addEventListener("click", function () {
      if (video.paused) { var p = video.play(); if (p && p.catch) p.catch(function () {}); } else video.pause();
    });
    sync();
    if (!video.paused) requestAnimationFrame(tick);
  }

  function initWipe(el) {
    var input = el.querySelector("input"), dragging = false, activeId = null;
    function set(pct) {
      pct = Math.max(0, Math.min(100, pct));
      var rounded = Math.round(pct);
      el.style.setProperty("--pos", pct + "%");
      input.value = String(rounded);
      input.setAttribute("aria-valuetext", rounded + "% simulation, " + (100 - rounded) + "% real");
    }
    function fromClientX(clientX) {
      var r = el.getBoundingClientRect();
      if (!r.width) return;
      set(((clientX - r.left) / r.width) * 100);
    }
    el.addEventListener("pointerdown", function (e) {
      if (e.pointerType === "mouse" && e.button !== 0) return;
      dragging = true;
      activeId = e.pointerId;
      try { el.setPointerCapture(e.pointerId); } catch (err) {}
      fromClientX(e.clientX);
      input.focus({ preventScroll: true });
      if (e.pointerType !== "touch") e.preventDefault();
    });
    el.addEventListener("pointermove", function (e) {
      if (!dragging || (activeId !== null && e.pointerId !== activeId)) return;
      fromClientX(e.clientX);
    });
    ["pointerup", "pointercancel", "lostpointercapture"].forEach(function (t) {
      el.addEventListener(t, function (e) {
        if (activeId === null || e.pointerId === activeId) {
          dragging = false;
          activeId = null;
        }
      });
    });
    input.addEventListener("input", function () { set(Number(input.value)); });
    input.addEventListener("change", function () { set(Number(input.value)); });
    set(Number(input.value));
  }

  function initFormat(group) {
    var slot = document.getElementById(group.getAttribute("data-target"));
    var buttons = group.querySelectorAll("button");
    var video = slot.querySelector("video"), img = slot.querySelector("img");
    function show(kind) {
      buttons.forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.kind === kind)); });
      if (kind === "gif") {
        if (!img.getAttribute("src")) img.setAttribute("src", img.dataset.src);
        video.pause();
        video.hidden = true;
        img.hidden = false;
      } else {
        img.hidden = true;
        video.hidden = false;
        var p = video.play();
        if (p && p.catch) p.catch(function () {});
      }
    }
    buttons.forEach(function (b) { b.addEventListener("click", function () { show(b.dataset.kind); }); });
  }

  function roundedBar(x, base, w, top) {
    var r = Math.min(4, base - top, w / 2);
    return "M" + x + "," + base + "V" + (top + r) + "Q" + x + "," + top + " " + (x + r) + "," + top +
      "H" + (x + w - r) + "Q" + (x + w) + "," + top + " " + (x + w) + "," + (top + r) + "V" + base + "Z";
  }

  function initCommits(el) {
    var rows = JSON.parse(el.getAttribute("data-rows"));
    var W = 1000, H = 280, L = 30, R = 4, T = 24, B = 30, max = 35, n = rows.length;
    var band = (W - L - R) / n, bw = Math.min(26, band - 4);
    var svg = svgEl(null, "svg", { viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": el.getAttribute("data-label") });
    function y(v) { return T + (H - T - B) * (1 - v / max); }
    [0, 10, 20, 30].forEach(function (v) {
      svgEl(svg, "line", { x1: L, x2: W - R, y1: y(v), y2: y(v), class: v ? "grid" : "base" });
      svgEl(svg, "text", { x: L - 8, y: y(v) + 4, "text-anchor": "end" }, String(v));
    });
    var peak = rows.reduce(function (a, r) { return r[1] > a[1] ? r : a; }, rows[0]);
    rows.forEach(function (r, i) {
      var cx = L + band * (i + 0.5), x = cx - bw / 2, top = y(r[1]), base = y(0);
      var g = svgEl(svg, "g", { class: "row" });
      svgEl(g, "rect", { class: "hl", x: L + band * i, y: T, width: band, height: H - T - B, fill: "transparent" });
      if (r[1] > 0) svgEl(g, "path", { d: roundedBar(x, base, bw, top), fill: "var(--com6)" });
      if (r === peak) svgEl(svg, "text", { x: i > n - 4 ? cx + bw / 2 : cx, y: top - 8, "text-anchor": i > n - 4 ? "end" : "middle", class: "lab" }, r[1] + " on " + r[0]);
      if (i % 5 === 0 || i === n - 1) svgEl(svg, "text", { x: cx, y: H - B + 19, "text-anchor": "middle" }, r[0]);
      var hit = svgEl(g, "rect", { class: "hit", x: L + band * i, y: T, width: band, height: H - T - B, tabindex: 0,
        "aria-label": r[0] + ": " + r[1] + " commits" + (r[2] ? ", " + r[2] : "") });
      hover(hit, "<b>" + r[0] + "</b> · " + r[1] + (r[1] === 1 ? " commit" : " commits") + (r[2] ? "<br>" + r[2] : ""));
      hit.addEventListener("mouseenter", function () { g.classList.add("on"); });
      hit.addEventListener("focus", function () { g.classList.add("on"); });
      hit.addEventListener("mouseleave", function () { g.classList.remove("on"); });
      hit.addEventListener("blur", function () { g.classList.remove("on"); });
    });
    el.appendChild(svg);
  }

  function initDumbbell(el) {
    var rows = JSON.parse(el.getAttribute("data-rows")), total = Number(el.getAttribute("data-max"));
    var W = 700, L = 150, R = 16, T = 8, rh = 30, B = 30, H = T + rows.length * rh + B;
    var svg = svgEl(null, "svg", { viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": el.getAttribute("data-label") });
    function x(v) { return L + (W - L - R) * v / total; }
    [0, 25, 50, total].forEach(function (v) {
      svgEl(svg, "line", { x1: x(v), x2: x(v), y1: T, y2: H - B, class: v ? "grid" : "base" });
      svgEl(svg, "text", { x: x(v), y: H - B + 18, "text-anchor": "middle" }, String(v));
    });
    rows.forEach(function (r, i) {
      var cy = T + rh * (i + 0.5);
      var g = svgEl(svg, "g", { class: "row" });
      svgEl(g, "rect", { class: "hl", x: 0, y: T + rh * i, width: W, height: rh, fill: "transparent" });
      svgEl(g, "text", { x: L - 14, y: cy + 4, "text-anchor": "end", class: "lab" }, r[0]);
      svgEl(g, "line", { x1: x(Math.min(r[1], r[2])), x2: x(Math.max(r[1], r[2])), y1: cy, y2: cy, stroke: "#c2c2c2", "stroke-width": 2 });
      svgEl(g, "circle", { cx: x(r[1]), cy: cy, r: 5.5, fill: "var(--old)", stroke: "#fff", "stroke-width": 2 });
      svgEl(g, "circle", { cx: x(r[2]), cy: cy, r: 5.5, fill: "var(--new)", stroke: "#fff", "stroke-width": 2 });
      if (r[3]) svgEl(g, "text", { x: (x(r[1]) + x(r[2])) / 2, y: cy - 8, "text-anchor": "middle" }, r[3]);
      var hit = svgEl(g, "rect", { class: "hit", x: 0, y: T + rh * i, width: W, height: rh, tabindex: 0,
        "aria-label": r[0] + ": old model " + r[1] + ", new model " + r[2] + " of " + total });
      hover(hit, "<b>" + r[0] + "</b><br>old model " + r[1] + " of " + total + "<br>new model " + r[2] + " of " + total);
      hit.addEventListener("mouseenter", function () { g.classList.add("on"); });
      hit.addEventListener("focus", function () { g.classList.add("on"); });
      hit.addEventListener("mouseleave", function () { g.classList.remove("on"); });
      hit.addEventListener("blur", function () { g.classList.remove("on"); });
    });
    el.appendChild(svg);
  }

  function initPlan(el) {
    var d = JSON.parse(document.getElementById(el.getAttribute("data-src")).textContent);
    var S = d.square_mm, half = 4 * S, fr = d.frame_mm / 2, baseR = d.base_diameter_mm / 2;
    var svg = svgEl(null, "svg", { viewBox: "-395 -292 790 532", role: "img", "aria-label": el.getAttribute("data-label") });
    function P(bx, by) { return { x: by, y: bx }; }
    function dist(a, b) { return Math.hypot(a[0] - b[0], a[1] - b[1]); }
    var axes = { com6: d.arms.com6.axis, com5: d.arms.com5.axis };
    svgEl(svg, "rect", { x: -fr, y: -fr, width: 2 * fr, height: 2 * fr, rx: 2, fill: "#eef0ec", stroke: "#c9cdc6", "stroke-width": 1 });
    var files = "abcdefgh";
    for (var f = 0; f < 8; f++) {
      for (var r = 0; r < 8; r++) {
        (function (f, r) {
          var name = files[f] + (r + 1);
          var cx = -half + (f + 0.5) * S, cy = -half + (r + 0.5) * S;
          var a6 = d.reach.com6.indexOf(name) >= 0, a5 = d.reach.com5.indexOf(name) >= 0;
          var cat = a6 && a5 ? "both" : (a6 ? "com6" : "com5");
          var p = P(cx, cy);
          var g = svgEl(svg, "g", { class: "sq", tabindex: 0, "aria-label": name + ": " + d.labels[cat] });
          svgEl(g, "rect", { x: p.x - S / 2, y: p.y - S / 2, width: S, height: S, fill: "var(--" + cat + ")" });
          svgEl(g, "text", { x: p.x, y: p.y + 3, "text-anchor": "middle" }, name);
          hover(g, function () {
            var miss = d.com5_missed[name];
            return "<b>" + name + "</b> · " + d.labels[cat] +
              "<br>centre " + fmt(dist([cx, cy], axes.com6)) + " mm from the COM6 axis, " + fmt(dist([cx, cy], axes.com5)) + " mm from COM5" +
              (miss ? "<br>COM5 reach check: " + miss : "");
          });
        })(f, r);
      }
    }
    function dimH(x1, x2, y, label, above) {
      svgEl(svg, "path", { class: "dim", d: "M" + x1 + "," + y + "H" + x2 + "M" + x1 + "," + (y - 4) + "v8M" + x2 + "," + (y - 4) + "v8" });
      svgEl(svg, "text", { class: "dimt", x: (x1 + x2) / 2, y: y + (above ? -5 : 13), "text-anchor": "middle" }, label);
    }
    dimH(-half, half, 153, "279 mm", false);
    dimH(-fr, fr, -151, "≈ 290 mm with frame", true);
    Object.keys(axes).forEach(function (k) {
      var a = axes[k], c = P(a[0], a[1]), arm = d.arms[k], s = c.x < 0 ? 1 : -1;
      var g = svgEl(svg, "g", { class: "pt", tabindex: 0, "aria-label": arm.name + " base" });
      svgEl(g, "circle", { cx: c.x, cy: c.y, r: baseR, fill: "#fff", stroke: "var(--ink-2)", "stroke-width": 1.2 });
      svgEl(g, "path", { d: "M" + (c.x - 7) + "," + c.y + "h14M" + c.x + "," + (c.y - 7) + "v14", stroke: "var(--ink)", "stroke-width": 1 });
      svgEl(g, "text", { class: "lab", x: c.x, y: c.y - 22, "text-anchor": "middle" }, arm.name);
      svgEl(g, "text", { class: "labm", x: c.x, y: c.y - 10, "text-anchor": "middle" }, arm.role);
      svgEl(g, "text", { class: "labm", x: c.x, y: c.y + 24, "text-anchor": "middle" }, "axis (" + fmt(a[0], 1) + ", " + fmt(a[1], 1) + ")");
      hover(g, "<b>" + arm.name + "</b>, " + arm.role + "<br>base axis (" + fmt(a[0], 2) + ", " + fmt(a[1], 2) + ") mm, yaw " + arm.yaw + "°<br>" +
        "centre " + arm.edge_mm + " mm from the board edge; base 158 mm wide");
      var front = c.x + s * baseR, edge = s * -half;
      dimH(Math.min(edge, front), Math.max(edge, front), c.y + 40, "≈ 80 mm", true);
    });
    d.tags.forEach(function (t) {
      var p = P(t.xy[0], t.xy[1]), out = p.y < 0 ? -1 : 1;
      var g = svgEl(svg, "g", { class: "pt", tabindex: 0, "aria-label": "Tag " + t.id });
      svgEl(g, "rect", { x: p.x - 7, y: p.y - 7, width: 14, height: 14, fill: "var(--ink)", stroke: "#fff", "stroke-width": 1 });
      svgEl(g, "rect", { x: p.x - 3, y: p.y - 3, width: 6, height: 6, fill: "#fff" });
      svgEl(g, "text", { class: "labm", x: p.x, y: p.y + out * 19 + 3, "text-anchor": "middle" }, String(t.id));
      hover(g, "<b>Tag " + t.id + "</b> at (" + fmt(t.xy[0], 1) + ", " + fmt(t.xy[1], 1) + ") mm<br>" + t.corner);
    });
    d.slots.forEach(function (s) {
      var p = P(s.xy[0], s.xy[1]);
      var g = svgEl(svg, "g", { class: "pt", tabindex: 0, "aria-label": s.arm + " capture slot (" + s.xy[0] + ", " + s.xy[1] + ")" });
      svgEl(g, "circle", { cx: p.x, cy: p.y, r: 7, fill: s.used ? "var(--ink-2)" : "#fff", stroke: "var(--ink-2)", "stroke-width": 1.3 });
      hover(g, "<b>" + s.arm + " capture slot</b> (" + fmt(s.xy[0]) + ", " + fmt(s.xy[1]) + ") mm<br>" + s.note);
    });
    svgEl(svg, "path", { d: "M0,-262V-236M-5,-243L0,-235L5,-243", stroke: "var(--ink-2)", "stroke-width": 1.2, fill: "none" });
    svgEl(svg, "text", { class: "dimt", x: 0, y: -270, "text-anchor": "middle" }, d.camera);
    el.appendChild(svg);
    if (el.scrollWidth > el.clientWidth) el.scrollLeft = (el.scrollWidth - el.clientWidth) / 2;
  }

  function initTries(el) {
    var d = JSON.parse(document.getElementById(el.getAttribute("data-src")).textContent);
    var fig = el.querySelector(".fig"), what = el.querySelector(".what"), steps = el.querySelector(".stepper");
    var prev = el.querySelector("[data-go='-1']"), next = el.querySelector("[data-go='1']");
    var k = 13, cx = 150, cy = 140, cur = 0;
    var svg = svgEl(null, "svg", { viewBox: "0 0 440 290", role: "img", "aria-label": el.getAttribute("data-label") });
    [4, 8].forEach(function (mm) {
      svgEl(svg, "circle", { cx: cx, cy: cy, r: mm * k, fill: "none", stroke: "var(--rule-2)", "stroke-dasharray": "3 4" });
      svgEl(svg, "text", { x: cx + mm * k * 0.72 + 3, y: cy - mm * k * 0.72 - 3, "font-size": 11, fill: "var(--muted)" }, mm + " mm");
    });
    svgEl(svg, "path", { d: "M" + (cx - 128) + "," + cy + "H" + (cx + 128) + "M" + cx + "," + (cy - 128) + "V" + (cy + 128), stroke: "var(--rule)", "stroke-width": 1 });
    svgEl(svg, "text", { x: cx + 128, y: cy + 30, "text-anchor": "end", "font-size": 11, fill: "var(--muted)" }, "sideways");
    svgEl(svg, "text", { x: cx + 6, y: cy + 126, "font-size": 11, fill: "var(--muted)" }, "towards the base");
    svgEl(svg, "text", { x: cx + 6, y: cy - 118, "font-size": 11, fill: "var(--muted)" }, "away from the base");
    var dots = [];
    d.tries.forEach(function (t, i) {
      if (i === 3) return;
      var g = svgEl(svg, "g", {});
      var c = svgEl(g, "circle", { cx: cx + t.side * k, cy: cy - t.radial * k, r: 11, fill: "#fff", stroke: "var(--ink)", "stroke-width": 1.5 });
      var label = i === 0 ? "1·4" : String(i + 1);
      svgEl(g, "text", { x: cx + t.side * k, y: cy - t.radial * k + 4, "text-anchor": "middle", "font-size": i === 0 ? 9.5 : 11.5, "font-weight": 600, fill: "var(--ink)" }, label);
      dots.push({ c: c, idx: i === 0 ? [0, 3] : [i] });
    });
    var hx = 330, levels = [0, -2, -4], hy = function (dz) { return 90 - dz * 22; };
    svgEl(svg, "text", { x: hx, y: 62, "font-size": 11, fill: "var(--muted)" }, "cup height");
    var marks = levels.map(function (dz) {
      svgEl(svg, "line", { x1: hx, x2: hx + 18, y1: hy(dz), y2: hy(dz), stroke: "var(--rule-2)", "stroke-width": 2 });
      var m = svgEl(svg, "circle", { cx: hx + 9, cy: hy(dz), r: 5, fill: "var(--accent)", opacity: 0 });
      svgEl(svg, "text", { x: hx + 26, y: hy(dz) + 4, "font-size": 11.5, fill: "var(--ink-2)" }, dz === 0 ? "pick height" : fmt(dz) + " mm");
      return { dz: dz, m: m };
    });
    fig.appendChild(svg);
    var stepDots = [];
    d.tries.forEach(function (t, i) {
      if (i) { var ln = document.createElement("span"); ln.className = "ln"; steps.appendChild(ln); }
      var b = document.createElement("button");
      b.type = "button"; b.className = "d"; b.setAttribute("aria-label", "Try " + (i + 1));
      b.addEventListener("click", function () { show(i); });
      steps.appendChild(b);
      stepDots.push(b);
    });
    var lines = steps.querySelectorAll(".ln");
    function show(i) {
      cur = i;
      var t = d.tries[i];
      dots.forEach(function (o) {
        var on = o.idx.indexOf(i) >= 0, done = o.idx.some(function (j) { return j < i; });
        o.c.setAttribute("fill", on ? "var(--accent-fill)" : (done ? "var(--rule)" : "#fff"));
        o.c.setAttribute("stroke", on ? "var(--accent)" : "var(--ink)");
      });
      marks.forEach(function (m) { m.m.setAttribute("opacity", m.dz === t.dz ? 1 : 0); });
      stepDots.forEach(function (b, j) {
        b.className = "d" + (j === i ? " on" : (j < i ? " done" : ""));
        b.setAttribute("aria-current", j === i ? "step" : "false");
      });
      lines.forEach(function (ln, j) { ln.className = "ln" + (j < i ? " done" : ""); });
      what.innerHTML = '<p class="t">Try ' + (i + 1) + " of 8</p><p><strong>" + t.height + "</strong>, " + t.offset + ".</p>" + (t.why ? "<p>" + t.why + "</p>" : "");
      prev.disabled = i === 0;
      next.disabled = i === d.tries.length - 1;
    }
    prev.addEventListener("click", function () { show(Math.max(0, cur - 1)); });
    next.addEventListener("click", function () { show(Math.min(d.tries.length - 1, cur + 1)); });
    show(0);
  }

  function initToc() {
    var links = Array.prototype.slice.call(document.querySelectorAll(".toc a"));
    if (!links.length) return;
    var targets = links.map(function (a) { return document.getElementById(a.getAttribute("href").slice(1)); });
    var queued = false;
    function update() {
      queued = false;
      var idx = 0, line = window.innerHeight * 0.3;
      targets.forEach(function (t, i) { if (t && t.getBoundingClientRect().top <= line) idx = i; });
      if (window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4) idx = targets.length - 1;
      links.forEach(function (a, i) { a.classList.toggle("on", i === idx); });
    }
    window.addEventListener("scroll", function () { if (!queued) { queued = true; requestAnimationFrame(update); } }, { passive: true });
    window.addEventListener("resize", update);
    update();
  }

  function initGallery(el) {
    var track = el.querySelector(".slides"), count = el.querySelector(".gcount"), dotsWrap = el.querySelector(".gdots");
    var n = track.children.length, cur = 0, scrollTick = null;
    var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var dots = [];
    if (dotsWrap) {
      for (var d = 0; d < n; d++) {
        (function (idx) {
          var b = document.createElement("button");
          b.type = "button";
          b.setAttribute("role", "tab");
          b.setAttribute("aria-label", "Step " + (idx + 1) + " of " + n);
          b.setAttribute("aria-selected", idx === 0 ? "true" : "false");
          b.addEventListener("click", function () { go(idx); });
          dotsWrap.appendChild(b);
          dots.push(b);
        })(d);
      }
    }
    function syncUi() {
      count.textContent = (cur + 1) + " / " + n;
      dots.forEach(function (b, idx) { b.setAttribute("aria-selected", idx === cur ? "true" : "false"); });
    }
    function go(i, instant) {
      cur = (i + n) % n;
      var target = track.children[cur];
      track.scrollTo({ left: target ? target.offsetLeft : cur * track.clientWidth, behavior: (instant || reduce) ? "auto" : "smooth" });
      syncUi();
    }
    el.querySelectorAll("[data-g]").forEach(function (b) {
      b.addEventListener("click", function () { go(cur + Number(b.getAttribute("data-g"))); });
    });
    track.addEventListener("scroll", function () {
      if (scrollTick) return;
      scrollTick = requestAnimationFrame(function () {
        scrollTick = null;
        if (!track.clientWidth) return;
        var i = Math.round(track.scrollLeft / track.clientWidth);
        if (i !== cur && i >= 0 && i < n) { cur = i; syncUi(); }
      });
    }, { passive: true });
    el.addEventListener("keydown", function (e) {
      if (e.key === "ArrowRight") { go(cur + 1); e.preventDefault(); }
      else if (e.key === "ArrowLeft") { go(cur - 1); e.preventDefault(); }
      else if (e.key === "Home") { go(0); e.preventDefault(); }
      else if (e.key === "End") { go(n - 1); e.preventDefault(); }
    });
    window.addEventListener("resize", function () {
      track.scrollLeft = cur * track.clientWidth;
    });
    syncUi();
  }

  function initDecoder(el) {
    var boardEl = el.querySelector(".dec-board"), panelEl = el.querySelector(".dec-panel");
    var btns = el.querySelectorAll(".seg button");
    var files = "abcdefgh";
    var scenarios = [
      {
        title: "Opening move: 1. e2 → e4",
        obs: "e2: empty (p=0.99) · e4: white (p=0.99) · 62 other squares unchanged",
        pieces: { a1:"w",b1:"w",c1:"w",d1:"w",e1:"w",f1:"w",g1:"w",h1:"w", a2:"w",b2:"w",c2:"w",d2:"w",f2:"w",g2:"w",h2:"w", e4:"w", a7:"b",b7:"b",c7:"b",d7:"b",e7:"b",f7:"b",g7:"b",h7:"b", a8:"b",b8:"b",c8:"b",d8:"b",e8:"b",f8:"b",g8:"b",h8:"b" },
        changed: ["e2", "e4"],
        cands: [["1. e2→e4 (Pawn)", "−0.04", true], ["1. e2→e3", "−9.20", false], ["no move", "−9.22", false]],
        note: "Only the e2 pawn can legally vacate e2 and occupy e4. Identical flat tops do not matter."
      },
      {
        title: "Capture: Qxf6 (black replaced by white)",
        obs: "d4: empty (p=0.99) · f6: white (p=0.99, was black) · 62 unchanged",
        pieces: { e1:"w",a1:"w",h1:"w",f6:"w",a2:"w",b2:"w",c2:"w",g2:"w",h2:"w", e8:"b",a8:"b",h8:"b",a7:"b",b7:"b",g7:"b",h7:"b" },
        changed: ["d4", "f6"],
        cands: [["Qxf6 (capture)", "−0.05", true], ["Qe5", "−9.18", false], ["no move", "−9.24", false]],
        note: "Occupancy flips from black to white on f6 while d4 becomes empty—a unique signature among legal moves."
      },
      {
        title: "Kingside castling: O-O (4 squares change)",
        obs: "e1, h1: empty (0.99) · f1, g1: white (0.99)",
        pieces: { a1:"w",f1:"w",g1:"w",a2:"w",b2:"w",c2:"w",f2:"w",g2:"w",h2:"w", e8:"b",a8:"b",h8:"b",a7:"b",b7:"b",g7:"b",h7:"b" },
        changed: ["e1", "f1", "g1", "h1"],
        cands: [["O-O (castling)", "−0.08", true], ["Kf1", "−13.8", false], ["Rg1", "−13.9", false]],
        note: "Simultaneous 4-square occupancy transition beats every single-piece move by more than 13 log-likelihood."
      },
      {
        title: "En passant: exd6 (3 squares change)",
        obs: "e5, d5: empty (0.99) · d6: white (0.99)",
        pieces: { e1:"w",d6:"w",a2:"w",b2:"w",g2:"w",h2:"w", e8:"b",a7:"b",b7:"b",g7:"b",h7:"b" },
        changed: ["e5", "d5", "d6"],
        cands: [["exd6 (en passant)", "−0.06", true], ["e5→e6", "−13.7", false], ["no move", "−13.9", false]],
        note: "Removing the adjacent pawn on d5 while landing on d6 uniquely identifies en passant over any quiet push."
      }
    ];
    function render(idx) {
      var s = scenarios[idx];
      btns.forEach(function (b, i) { b.setAttribute("aria-pressed", String(i === idx)); });
      var grid = '<div class="dec-grid">';
      for (var r = 8; r >= 1; r--) {
        for (var f = 0; f < 8; f++) {
          var sq = files[f] + r;
          var dark = (f + r) % 2 === 0;
          var chg = s.changed.indexOf(sq) >= 0;
          var tok = s.pieces[sq] ? '<span class="tok ' + s.pieces[sq] + '"></span>' : "";
          grid += '<div class="dec-sq ' + (dark ? "d" : "l") + (chg ? " chg" : "") + '" title="' + sq + '">' + tok + (chg ? '<span class="lbl">' + sq + "</span>" : "") + "</div>";
        }
      }
      grid += "</div>";
      boardEl.innerHTML = grid;
      var rows = s.cands.map(function (c) {
        return '<tr' + (c[2] ? ' class="win"' : "") + "><td>" + c[0] + '</td><td class="sc">' + c[1] + (c[2] ? " (ok)" : "") + "</td></tr>";
      }).join("");
      panelEl.innerHTML = '<p class="dec-h">' + s.title + '</p><div class="dec-obs">' + s.obs + '</div><table class="dec-rows"><tbody>' + rows + '</tbody></table><p class="dec-note">' + s.note + "</p>";
    }
    btns.forEach(function (b) { b.addEventListener("click", function () { render(Number(b.getAttribute("data-sc"))); }); });
    render(0);
  }

  document.querySelectorAll("[data-video]").forEach(initVideo);
  document.querySelectorAll(".wipe").forEach(initWipe);
  document.querySelectorAll(".seg[data-target]").forEach(initFormat);
  document.querySelectorAll(".chart.commits").forEach(initCommits);
  document.querySelectorAll(".chart.dumbbell").forEach(initDumbbell);
  document.querySelectorAll(".plan").forEach(initPlan);
  document.querySelectorAll(".tries").forEach(initTries);
  document.querySelectorAll("[data-gallery]").forEach(initGallery);
  document.querySelectorAll("[data-decoder]").forEach(initDecoder);
  initToc();
})();
