/* MUSIC-AI Studio front-end: talks to server.py JSON API. */
(function () {
  "use strict";

  var state = {
    profile: null,
    takeFile: null,
    lastGen: null,
    lastTrack: null
  };

  function $(id) { return document.getElementById(id); }

  function toast(msg) {
    var el = $("toast");
    if (!el) return;
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(el._t);
    el._t = setTimeout(function () { el.classList.remove("show"); }, 3200);
  }

  function showError(id, msg) {
    var el = $(id);
    if (!el) return;
    if (!msg) { el.hidden = true; el.textContent = ""; return; }
    el.hidden = false;
    el.textContent = msg;
  }

  function api(path, options) {
    return fetch(path, options).then(function (res) {
      return res.json().catch(function () { return { ok: false, error: "Server returned an invalid response." }; })
        .then(function (data) {
          if (!res.ok || data.ok === false) {
            throw new Error(data.error || ("Request failed (" + res.status + ")."));
          }
          return data;
        });
    });
  }

  function busy(btn, text) {
    if (!btn) return function () {};
    var old = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span>' + text;
    return function () { btn.disabled = false; btn.innerHTML = old; };
  }

  function el(tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  }

  function measure(label, value, sub) {
    var box = el("div", "measure");
    box.appendChild(el("span", null, label));
    box.appendChild(el("strong", null, value));
    if (sub) box.appendChild(el("small", null, sub));
    return box;
  }

  /* ───────────── Tabs ───────────── */
  var tabs = Array.prototype.slice.call(document.querySelectorAll(".studio-tab"));
  function activatePanel(id) {
    tabs.forEach(function (t) {
      var on = t.dataset.panel === id;
      t.classList.toggle("active", on);
      t.setAttribute("aria-selected", on ? "true" : "false");
    });
    Array.prototype.slice.call(document.querySelectorAll(".studio-panel")).forEach(function (p) {
      var on = p.id === id;
      p.classList.toggle("active", on);
      p.hidden = !on;
    });
    if (id === "panel-profile") loadProfile();
    if (id === "panel-recommend" || id === "panel-generate") loadProfile();
  }
  tabs.forEach(function (t) {
    t.addEventListener("click", function () { activatePanel(t.dataset.panel); });
  });

  /* ───────────── Status ───────────── */
  function loadStatus() {
    var box = $("statusBox");
    if (!box) return;
    api("/api/status").then(function (d) {
      box.innerHTML = "";
      var strong = el("strong", null, "Server online · " + d.name);
      box.appendChild(strong);
      box.appendChild(document.createTextNode(" Analysis, recommendation, generation, and profile are working. Neural models are not implemented; see the note above."));
    }).catch(function (err) {
      box.textContent = "Server status unavailable: " + err.message + " Start it with: python server.py";
    });
  }

  /* ───────────── Profile ───────────── */
  function loadProfile() {
    return api("/api/profile").then(function (d) {
      state.profile = d.profile;
      renderProfile();
      updateRangeOptions();
      return state.profile;
    }).catch(function (err) {
      showError("profileError", err.message);
    });
  }

  function updateRangeOptions() {
    var p = state.profile;
    var has = !!(p && p.vocal && p.vocal.range_low_midi !== null && p.vocal.range_low_midi !== undefined);
    var label = has ? (" (" + p.vocal.range_low + "–" + p.vocal.range_high + ")") : " (no range saved yet)";
    [["recUseRange", "Use my vocal range from the profile"], ["genUseRange", "Fit melody to my vocal range"]].forEach(function (pair) {
      var cb = $(pair[0]);
      var txt = $(pair[0] === "recUseRange" ? "recRangeText" : "genRangeText");
      if (cb) cb.disabled = !has;
      if (txt) txt.textContent = pair[1] + label;
    });
  }

  function renderProfile() {
    var p = state.profile;
    if (!p) return;
    var vocalBox = $("profileVocal"), tasteBox = $("profileTaste"),
        consentBox = $("profileConsents"), historyBox = $("profileHistory");
    if (!vocalBox) return;

    /* Vocal */
    vocalBox.innerHTML = "";
    vocalBox.appendChild(el("h3", null, "Vocal profile"));
    if (p.vocal && p.vocal.range_low_midi !== null && p.vocal.range_low_midi !== undefined) {
      var g = el("div", "measured-grid");
      g.appendChild(measure("Estimated range", p.vocal.range_low + " – " + p.vocal.range_high, "from singing analysis"));
      g.appendChild(measure("Comfortable key", p.vocal.comfortable_key || "Not set", "optional"));
      vocalBox.appendChild(g);
      vocalBox.appendChild(el("p", "profile-empty", "Source: " + (p.vocal.source || "singing analysis") + ". Saved on " + (p.vocal.updated_at || "n/a") + "."));
    } else {
      vocalBox.appendChild(el("p", "profile-empty", "No vocal range saved. Run an analysis with “Save estimated range to my profile” checked."));
    }

    /* Taste */
    tasteBox.innerHTML = "";
    tasteBox.appendChild(el("h3", null, "Taste profile (learned from your feedback)"));
    var lg = p.taste && p.taste.liked_genres ? p.taste.liked_genres : {};
    var li = p.taste && p.taste.liked_instruments ? p.taste.liked_instruments : {};
    function addBars(title, map) {
      tasteBox.appendChild(el("h4", null, title));
      var keys = Object.keys(map).filter(function (k) { return map[k] > 0; });
      if (!keys.length) {
        tasteBox.appendChild(el("p", "profile-empty", "No positive signals yet. Use “More like this” in Recommend."));
        return;
      }
      keys.sort(function (a, b) { return map[b] - map[a]; }).slice(0, 6).forEach(function (k) {
        var max = Math.max.apply(null, keys.map(function (x) { return map[x]; })) || 1;
        var row = el("div", "taste-bar");
        row.appendChild(el("span", "t-name", k));
        var track = el("span", "t-track");
        var fill = el("span", "t-fill");
        fill.style.width = Math.max(6, Math.round(map[k] / max * 100)) + "%";
        track.appendChild(fill);
        row.appendChild(track);
        row.appendChild(el("span", null, String(map[k])));
        tasteBox.appendChild(row);
      });
    }
    addBars("Genres", lg);
    addBars("Instruments", li);
    tasteBox.appendChild(el("h4", null, "Blocked genres"));
    var blocked = (p.constraints && p.constraints.blocked_genres) || [];
    var row = el("div", "tag-row");
    if (!blocked.length) tasteBox.appendChild(el("p", "profile-empty", "None blocked."));
    else blocked.forEach(function (g) { row.appendChild(el("span", "tag-chip block", g)); });
    if (blocked.length) tasteBox.appendChild(row);

    /* Consents */
    consentBox.innerHTML = "";
    consentBox.appendChild(el("h3", null, "Consents"));
    consentBox.appendChild(el("p", "profile-empty", "All consents are off by default. You control each one separately."));
    var consents = p.consents || {};
    [["analysis_storage", "Save vocal range from analysis"],
     ["model_improvement", "Use my feedback to improve models (not active in this demo)"],
     ["voice_synthesis", "Voice synthesis (disabled by design: no voice cloning in v1)"]].forEach(function (pair) {
      var label = el("label", "check-line");
      var cb = document.createElement("input");
      cb.type = "checkbox";
      cb.checked = !!consents[pair[0]];
      cb.disabled = pair[0] === "voice_synthesis";
      cb.addEventListener("change", function () {
        var payload = { consents: {} };
        payload.consents[pair[0]] = cb.checked;
        api("/api/profile", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) })
          .then(function (d) { state.profile = d.profile; renderProfile(); toast("Consent updated."); })
          .catch(function (e) { toast(e.message); });
      });
      label.appendChild(cb);
      label.appendChild(el("span", null, pair[1]));
      consentBox.appendChild(label);
    });

    /* History */
    historyBox.innerHTML = "";
    historyBox.appendChild(el("h3", null, "Recent history"));
    var hist = (p.history || []).slice().reverse().slice(0, 12);
    if (!hist.length) {
      historyBox.appendChild(el("p", "profile-empty", "No activity yet."));
    } else {
      var ul = el("ul", "history-list");
      hist.forEach(function (h) {
        var li = el("li");
        li.appendChild(el("time", null, (h.ts || "").replace("T", " ").replace("+00:00", " UTC")));
        var text = h.type + ": " + (h.action || h.summary || "");
        if (h.track) text += " — " + h.track.title + " (" + h.track.genre + ")";
        if (h.interpretation_id) text += " [" + h.interpretation_id + "]";
        if (h.rating) text += " rating " + h.rating + "/5";
        li.appendChild(document.createTextNode(text));
        ul.appendChild(li);
      });
      historyBox.appendChild(ul);
    }
  }

  var exportBtn = $("exportProfile");
  if (exportBtn) exportBtn.addEventListener("click", function () {
    if (!state.profile) return;
    var blob = new Blob([JSON.stringify(state.profile, null, 2)], { type: "application/json" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "music-ai-profile.json";
    a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
    toast("Profile exported.");
  });

  function deleteScope(scope, label) {
    api("/api/profile?scope=" + scope, { method: "DELETE" }).then(function (d) {
      state.profile = d.profile;
      renderProfile();
      updateRangeOptions();
      toast(label + " deleted.");
    }).catch(function (e) { toast(e.message); });
  }
  var dv = $("deleteVocal"); if (dv) dv.addEventListener("click", function () { deleteScope("vocal", "Vocal range"); });
  var dt = $("deleteTaste"); if (dt) dt.addEventListener("click", function () { deleteScope("taste", "Taste profile and blocks"); });
  var dh = $("deleteHistory"); if (dh) dh.addEventListener("click", function () { deleteScope("history", "History"); });
  var da = $("deleteAll"); if (da) da.addEventListener("click", function () {
    if (window.confirm("Delete all stored profile data (taste, vocal range, consents, history)?")) deleteScope("all", "All profile data");
  });

  /* ───────────── Analysis ───────────── */
  function bindFileDrop(dropId, inputId, nameId, onPick) {
    var drop = $(dropId), input = $(inputId), name = $(nameId);
    if (!drop || !input) return;
    input.addEventListener("change", function () {
      var f = input.files && input.files[0];
      if (f) { name.textContent = f.name + " (" + (f.size / 1024).toFixed(0) + " KB)"; onPick(f); }
    });
    ["dragover", "dragenter"].forEach(function (ev) {
      drop.addEventListener(ev, function (e) { e.preventDefault(); drop.classList.add("dragover"); });
    });
    ["dragleave", "drop"].forEach(function (ev) {
      drop.addEventListener(ev, function (e) { e.preventDefault(); drop.classList.remove("dragover"); });
    });
    drop.addEventListener("drop", function (e) {
      var f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
      if (!f) return;
      name.textContent = f.name + " (" + (f.size / 1024).toFixed(0) + " KB)";
      onPick(f);
    });
  }
  var refFile = null;
  bindFileDrop("audioDrop", "audioFile", "audioFileName", function (f) { state.takeFile = f; });
  bindFileDrop("refDrop", "refFile", "refFileName", function (f) { refFile = f; });
  // Prevent the label click from opening a file dialog when a file is dropped on the whole label.
  Array.prototype.slice.call(document.querySelectorAll(".file-drop")).forEach(function (label) {
    label.addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); var inp = label.querySelector("input"); if (inp) inp.click(); }
    });
  });

  var tol = $("tolerance");
  if (tol) tol.addEventListener("input", function () { $("tolValue").textContent = tol.value; });

  var demoBtn = $("demoBtn");
  if (demoBtn) demoBtn.addEventListener("click", function () {
    var done = busy(demoBtn, "Loading demo…");
    fetch("/api/demo-take").then(function (res) {
      if (!res.ok) throw new Error("Could not create demo take.");
      return res.blob();
    }).then(function (blob) {
      var f = new File([blob], "music-ai-demo-take.wav", { type: "audio/wav" });
      state.takeFile = f;
      $("audioFileName").textContent = f.name + " (synthetic demo: last two notes about 42 cents flat)";
      done();
      runAnalysis();
    }).catch(function (e) { done(); showError("analyzeError", e.message); });
  });

  var vocalBtn = $("vocalBtn");
  if (vocalBtn) vocalBtn.addEventListener("click", function () {
    var sel = $("vocalExample");
    var fileName = sel ? sel.value : "vocadito_10.wav";
    var label = sel && sel.options[sel.selectedIndex] ? sel.options[sel.selectedIndex].textContent : fileName;
    var done = busy(vocalBtn, "Loading vocal…");
    fetch("/assets/audio/vocadito/" + encodeURIComponent(fileName)).then(function (res) {
      if (!res.ok) throw new Error("Could not load the real vocal example.");
      return res.blob();
    }).then(function (blob) {
      var f = new File([blob], fileName, { type: "audio/wav" });
      state.takeFile = f;
      $("audioFileName").textContent = label + " (real vocal example, vocadito, CC BY 4.0)";
      done();
      runAnalysis();
    }).catch(function (e) { done(); showError("analyzeError", e.message); });
  });

  var analyzeBtn = $("analyzeBtn");
  if (analyzeBtn) analyzeBtn.addEventListener("click", runAnalysis);

  function runAnalysis() {
    var file = state.takeFile;
    if (!file) file = $("audioFile").files && $("audioFile").files[0];
    if (!file) { showError("analyzeError", "Choose a WAV file first, or press “Use demo take” or “Use real vocal example”."); return; }
    if (!/\.wav$/i.test(file.name) && file.type.indexOf("wav") === -1) {
      showError("analyzeError", "Only WAV files are supported in this prototype. Convert the recording to WAV first.");
      return;
    }
    showError("analyzeError", "");
    var done = busy($("analyzeBtn"), "Analyzing…");
    var fd = new FormData();
    fd.append("audio", file, file.name);
    if (refFile) fd.append("reference", refFile, refFile.name);
    fd.append("tolerance_cents", $("tolerance").value);
    fd.append("save_profile", $("saveProfile").checked ? "true" : "false");
    api("/api/analyze", { method: "POST", body: fd }).then(function (d) {
      done();
      renderAnalysis(d.report);
      if (d.report.profile_saved) { toast("Range saved to profile."); loadProfile(); }
    }).catch(function (e) { done(); showError("analyzeError", e.message); });
  }

  function renderAnalysis(r) {
    $("analyzeEmpty").hidden = true;
    $("analyzeContent").hidden = false;
    var q = r.quality || {};
    var qBox = $("qualityBox");
    qBox.innerHTML = "";
    if (q.ok) {
      var pass = el("div", "quality-pass");
      pass.appendChild(el("strong", null, "Quality gate: passed. "));
      pass.appendChild(document.createTextNode("Duration " + q.duration_s + " s · peak " + q.peak + " · RMS " + q.rms_dbfs + " dBFS · dynamic-range proxy " + q.snr_proxy_db + " dB · clipping " + (q.clipped_fraction * 100).toFixed(1) + "%."));
      qBox.appendChild(pass);
    } else {
      var fail = el("div", "quality-fail");
      fail.appendChild(el("strong", null, "Quality gate: not usable. "));
      fail.appendChild(document.createTextNode((q.reasons || []).join(" · ") || "The recording failed the input checks."));
      fail.appendChild(el("div", null, "Re-record with a quieter room, lower gain (no clipping), and a longer clip (at least 1 s)."));
      qBox.appendChild(fail);
    }

    var m = r.measured || {};
    var grid = $("measuredGrid");
    grid.innerHTML = "";
    var chart = $("pitchChart");
    chart.innerHTML = "";
    var notesWrap = $("notesWrap");
    notesWrap.innerHTML = "";
    var interpList = $("interpList");
    interpList.innerHTML = "";
    $("referenceWrap").hidden = true;
    $("measuredMeta").textContent = r.model ? (r.model.pipeline + " · " + r.elapsed_s + " s") : "";

    if (!r.ok || m.range_low_midi === undefined) {
      grid.appendChild(el("p", "profile-empty", m.note || "No reliable measurements were produced."));
      $("analyzeProvenance").textContent = "Provenance: " + (r.model ? r.model.provenance : "musicai-input");
      return;
    }

    grid.appendChild(measure("In-tune rate", Math.round(m.in_tune_rate * 100) + "%", "within ±" + r.model.tolerance_cents + " cents"));
    grid.appendChild(measure("Mean deviation", m.mean_abs_cents + " cents", "from nearest semitone"));
    grid.appendChild(measure("Estimated range", m.range_low + " – " + m.range_high, "central 90% of voiced frames"));
    grid.appendChild(measure("Tessitura", m.tessitura, "median pitch"));
    grid.appendChild(measure("Notes detected", String(m.note_count), m.flat_notes + " flat · " + m.sharp_notes + " sharp"));
    grid.appendChild(measure("Vibrato proxy", m.vibrato_proxy_cents + " cents", "local pitch variation"));
    grid.appendChild(measure("Voiced fraction", Math.round(m.voiced_fraction * 100) + "%", m.voiced_seconds + " s of singing"));
    grid.appendChild(measure("Flat / sharp frames", Math.round(m.flat_rate * 100) + "% / " + Math.round(m.sharp_rate * 100) + "%", "beyond ±" + r.model.tolerance_cents + " cents"));
    grid.appendChild(measure("Brightness", Math.round(m.spectral_centroid_hz) + " Hz", "spectral centroid"));

    drawChart(r.chart || {});

    if (m.notes && m.notes.length) {
      var tbl = el("table");
      var thead = el("thead");
      var hr = el("tr");
      ["Note", "Start", "End", "Deviation", "Status"].forEach(function (h) { hr.appendChild(el("th", null, h)); });
      thead.appendChild(hr);
      tbl.appendChild(thead);
      var tb = el("tbody");
      m.notes.forEach(function (n) {
        var tr = el("tr");
        tr.appendChild(el("td", null, n.note));
        tr.appendChild(el("td", null, n.start_s.toFixed(2) + " s"));
        tr.appendChild(el("td", null, n.end_s.toFixed(2) + " s"));
        var off = n.cents_offset;
        var cls = Math.abs(off) > r.model.tolerance_cents ? "flat-cell" : "ok-cell";
        tr.appendChild(el("td", cls, (off > 0 ? "+" : "") + off.toFixed(1) + " cents"));
        tr.appendChild(el("td", cls, Math.abs(off) <= r.model.tolerance_cents ? "in tolerance" : (off < 0 ? "flat" : "sharp")));
        tb.appendChild(tr);
      });
      tbl.appendChild(tb);
      var wrap = el("div", "notes-wrap");
      wrap.appendChild(el("h4", null, "Detected notes (first " + m.notes.length + ")"));
      wrap.appendChild(tbl);
      notesWrap.appendChild(wrap);
    }

    if (r.reference) {
      var rw = $("referenceWrap");
      rw.hidden = false;
      rw.innerHTML = "";
      var box = el("div", "ref-box");
      if (r.reference.error) {
        box.appendChild(el("strong", null, "Reference could not be analyzed: "));
        box.appendChild(document.createTextNode(r.reference.error));
      } else {
        var d = r.reference.dtw || {};
        box.appendChild(el("strong", null, "Reference comparison (DTW on log-pitch): "));
        box.appendChild(document.createTextNode(
          "mean pitch difference " + (d.mean_abs_cents !== null && d.mean_abs_cents !== undefined ? d.mean_abs_cents + " cents" : "n/a") +
          ", signed offset " + (d.mean_signed_cents !== null && d.mean_signed_cents !== undefined ? (d.mean_signed_cents > 0 ? "+" : "") + d.mean_signed_cents + " cents" : "n/a") +
          " (" + (d.mean_signed_cents > 0 ? "sharp" : "flat") + "), aligned voiced frames " + d.voiced_aligned_frames +
          ", take " + r.reference.duration_take_s + " s vs reference " + r.reference.duration_ref_s + " s."
        ));
      }
      rw.appendChild(box);
    }

    (r.interpretations || []).forEach(function (it) {
      var item = el("li", "interp-item");
      item.appendChild(el("p", null, it.text));
      item.appendChild(el("span", "interp-cue", "Cue: " + it.cue + " · confidence: " + it.confidence + " · hypothesis only"));
      var actions = el("div", "interp-actions");
      var agree = el("button", "mini-btn", "Agree");
      var disagree = el("button", "mini-btn", "Disagree");
      var status = el("span", "interp-status");
      function send(action, label) {
        api("/api/feedback", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ action: action, interpretation_id: it.id })
        }).then(function () {
          agree.classList.toggle("active", action === "interpretation_agree");
          disagree.classList.toggle("active", action === "interpretation_disagree");
          status.textContent = label + " — stored as labeled feedback. Measurements never change.";
          toast("Feedback saved.");
        }).catch(function (e) { toast(e.message); });
      }
      agree.addEventListener("click", function () { send("interpretation_agree", "Marked as useful"); });
      disagree.addEventListener("click", function () { send("interpretation_disagree", "Correction recorded"); });
      actions.appendChild(agree);
      actions.appendChild(disagree);
      actions.appendChild(status);
      item.appendChild(actions);
      interpList.appendChild(item);
    });

    $("analyzeProvenance").textContent =
      "Provenance: " + r.model.provenance + " · tolerance ±" + r.model.tolerance_cents + " cents · " + r.model.sample_rate + " Hz · generated " + r.model.generated_at +
      " · Audio is analyzed in memory and not stored.";
  }

  function drawChart(chart) {
    var host = $("pitchChart");
    if (!host) return;
    host.innerHTML = "";
    var times = chart.times || [], midis = chart.midi || [];
    if (!times.length) { host.appendChild(el("p", "profile-empty", "No pitch contour available.")); return; }
    var W = 600, H = 190, padL = 40, padR = 12, padT = 12, padB = 24;
    var valid = midis.filter(function (v) { return v !== null && v !== undefined; });
    var minM = Math.floor(Math.min.apply(null, valid)) - 1;
    var maxM = Math.ceil(Math.max.apply(null, valid)) + 1;
    if (maxM - minM < 6) { var mid = (maxM + minM) / 2; minM = mid - 3; maxM = mid + 3; }
    var maxT = times[times.length - 1] || 1;
    var NS = "http://www.w3.org/2000/svg";
    var svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", "0 0 " + W + " " + H);
    svg.setAttribute("preserveAspectRatio", "none");
    function x(t) { return padL + (t / maxT) * (W - padL - padR); }
    function y(m) { return padT + (1 - (m - minM) / (maxM - minM)) * (H - padT - padB); }
    var names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];

    // Horizontal lines at semitones (label a few).
    for (var m = Math.ceil(minM); m <= Math.floor(maxM); m++) {
      if (m % 12 !== 0 && m % 12 !== 4 && m % 12 !== 7 && m % 12 !== 9) continue;
      var line = document.createElementNS(NS, "line");
      line.setAttribute("x1", padL); line.setAttribute("x2", W - padR);
      line.setAttribute("y1", y(m)); line.setAttribute("y2", y(m));
      line.setAttribute("stroke", "rgba(255,255,255,0.08)"); line.setAttribute("stroke-width", "1");
      svg.appendChild(line);
      var lbl = document.createElementNS(NS, "text");
      lbl.setAttribute("x", 4); lbl.setAttribute("y", y(m) + 3);
      lbl.setAttribute("fill", "#8a84a3"); lbl.setAttribute("font-size", "9");
      lbl.textContent = names[((m % 12) + 12) % 12] + (Math.floor(m / 12) - 1);
      svg.appendChild(lbl);
    }
    // Time ticks.
    for (var k = 0; k <= 4; k++) {
      var tt = maxT * k / 4;
      var tl = document.createElementNS(NS, "line");
      tl.setAttribute("x1", x(tt)); tl.setAttribute("x2", x(tt));
      tl.setAttribute("y1", padT); tl.setAttribute("y2", H - padB);
      tl.setAttribute("stroke", "rgba(255,255,255,0.05)"); tl.setAttribute("stroke-width", "1");
      svg.appendChild(tl);
      var txl = document.createElementNS(NS, "text");
      txl.setAttribute("x", x(tt)); txl.setAttribute("y", H - 8);
      txl.setAttribute("fill", "#8a84a3"); txl.setAttribute("font-size", "9"); txl.setAttribute("text-anchor", "middle");
      txl.textContent = tt.toFixed(1) + "s";
      svg.appendChild(txl);
    }
    // Contour as polylines split on unvoiced gaps.
    var seg = [], pathD = "";
    for (var i = 0; i < times.length; i++) {
      var v = midis[i];
      if (v === null || v === undefined) {
        if (seg.length > 1) {
          pathD += "M" + seg.map(function (p, idx) { return (idx ? "L" : "") + p[0].toFixed(1) + " " + p[1].toFixed(1); }).join(" ") + " ";
        }
        seg = [];
      } else {
        seg.push([x(times[i]), y(v)]);
      }
    }
    if (seg.length > 1) pathD += "M" + seg.map(function (p, idx) { return (idx ? "L" : "") + p[0].toFixed(1) + " " + p[1].toFixed(1); }).join(" ");
    var path = document.createElementNS(NS, "path");
    path.setAttribute("d", pathD);
    path.setAttribute("fill", "none");
    path.setAttribute("stroke", "#9c8dff");
    path.setAttribute("stroke-width", "2.4");
    path.setAttribute("stroke-linejoin", "round");
    path.setAttribute("stroke-linecap", "round");
    path.setAttribute("vector-effect", "non-scaling-stroke");
    svg.appendChild(path);

    // Mark detected note starts.
    (chart.note_events || []).forEach(function (n) {
      var c = document.createElementNS(NS, "circle");
      c.setAttribute("cx", x(n.start_s)); c.setAttribute("cy", y(n.midi));
      c.setAttribute("r", "3"); c.setAttribute("fill", Math.abs(n.cents_offset) > 50 ? "#ffb86b" : "#4fd1c5");
      svg.appendChild(c);
    });
    host.appendChild(svg);
  }

  /* ───────────── Recommend ───────────── */
  var div = $("recDiversity");
  if (div) div.addEventListener("input", function () { $("divValue").textContent = Number(div.value).toFixed(2); });

  var recBtn = $("recBtn");
  if (recBtn) recBtn.addEventListener("click", function () {
    showError("recError", "");
    var done = busy(recBtn, "Ranking…");
    var payload = {
      current: $("recCurrent").value,
      desired: $("recDesired").value,
      limit: Number($("recLimit").value),
      diversity: Number($("recDiversity").value),
      use_vocal_range: $("recUseRange").checked
    };
    api("/api/recommend", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) })
      .then(function (d) { done(); renderRecommendations(d.result); })
      .catch(function (e) { done(); showError("recError", e.message); });
  });

  function renderRecommendations(res) {
    var meta = $("recMeta");
    meta.hidden = false;
    meta.textContent = "Mood: feel “" + res.mood.current + "” → want to “" + res.mood.desired + "” · catalog " + res.catalog_size + " tracks" +
      (res.used_vocal_range ? " · vocal range filter ON (" + res.used_vocal_range.low_midi.toFixed(0) + "–" + res.used_vocal_range.high_midi.toFixed(0) + " MIDI)" : " · vocal range filter off") +
      ". " + res.explanation;
    var list = $("recList");
    list.innerHTML = "";
    res.tracks.forEach(function (t) {
      var li = el("li", "rec-item");
      var art = el("span", "rec-art", t.glyph);
      art.style.background = "linear-gradient(140deg," + t.color + ",#141027)";
      var body = el("div");
      body.appendChild(el("div", "rec-title", t.title + " · " + t.genre));
      body.appendChild(el("div", "rec-sub", t.artist + " · " + t.tempo + " BPM · vocal range " + t.vocal_range + " · score " + t.score.toFixed(2) + (t.range_fit !== null ? " · range fit " + t.range_fit.toFixed(2) : "")));
      body.appendChild(el("p", "rec-why", t.why));
      var actions = el("div", "rec-actions");
      [["like", "More like this"], ["skip", "Not for me"], ["too_sad", "Too sad"], ["block_genre", "Block genre"]].forEach(function (pair) {
        var b = el("button", "mini-btn", pair[1]);
        b.type = "button";
        b.addEventListener("click", function () {
          api("/api/feedback", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ action: pair[0], track: { id: t.id, title: t.title, genre: t.genre, instruments: t.instruments } })
          }).then(function (d) {
            state.profile = d.profile;
            renderProfile();
            updateRangeOptions();
            toast(pair[0] === "block_genre" ? ("Blocked genre: " + t.genre) : ("Feedback saved: " + pair[1].toLowerCase() + ".") + (pair[0] === "block_genre" ? "" : " Press Recommend tracks again to see the change."));
            if (pair[0] === "block_genre") { li.style.opacity = "0.45"; actions.querySelectorAll("button").forEach(function (x) { x.disabled = true; }); }
          }).catch(function (e) { toast(e.message); });
        });
        actions.appendChild(b);
      });
      body.appendChild(actions);
      var badges = el("div", "rec-badges");
      var cb = el("span", "badge " + (t.confidence === "high" ? "badge-conf-high" : "badge-conf-mid"), "Confidence: " + t.confidence);
      badges.appendChild(cb);
      if (t.exploratory) badges.appendChild(el("span", "badge badge-explore", "Exploratory"));
      li.appendChild(art); li.appendChild(body); li.appendChild(badges);
      list.appendChild(li);
    });
    var foot = $("recFoot");
    foot.hidden = false;
    foot.textContent = res.label + " " + "Feedback updates the taste vector in this browser's profile. You can delete it in the Profile tab.";
  }

  /* ───────────── Generate ───────────── */
  function bindSlider(id, labelId, fmt) {
    var s = $(id);
    if (!s) return;
    s.addEventListener("input", function () { $(labelId).textContent = fmt ? fmt(s.value) : s.value; });
  }
  bindSlider("genTempo", "tempoValue");
  bindSlider("genDuration", "durValue");

  function currentControls() {
    var inst = [];
    Array.prototype.slice.call(document.querySelectorAll(".inst-fieldset input:checked")).forEach(function (c) { inst.push(c.value); });
    return {
      mood: $("genMood").value,
      genre: $("genGenre").value,
      tempo: Number($("genTempo").value),
      key: $("genKey").value,
      duration: Number($("genDuration").value),
      instruments: inst,
      use_vocal_range: $("genUseRange").checked
    };
  }

  var genBtn = $("genBtn");
  if (genBtn) genBtn.addEventListener("click", function () { runGenerate(false); });
  var varBtn = $("genVariation");
  if (varBtn) varBtn.addEventListener("click", function () { runGenerate(true); });

  function runGenerate(isVariation) {
    showError("genError", "");
    var controls = currentControls();
    if (!controls.instruments.length) { showError("genError", "Choose at least one instrument."); return; }
    var done = busy(isVariation ? varBtn : genBtn, "Composing…");
    api("/api/generate", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(controls) })
      .then(function (d) {
        done();
        state.lastGen = d;
        $("genEmpty").hidden = true;
        $("genContent").hidden = false;
        $("genAudio").src = d.wav_url + "?t=" + Date.now();
        $("genWavLink").href = d.wav_url;
        $("genWavLink").setAttribute("download", "music-ai-" + d.id + ".wav");
        $("genMidiLink").href = d.midi_url;
        $("genMidiLink").setAttribute("download", "music-ai-" + d.id + ".mid");
        $("genEngine").textContent = d.meta.disclosure + " Engine: " + d.meta.engine + ". Seed " + d.seed + ".";
        var grid = $("genControlsGrid");
        grid.innerHTML = "";
        var c = d.controls;
        grid.appendChild(measure("Mood", c.mood, "controls mood and mode"));
        grid.appendChild(measure("Genre", c.genre, "stored label; does not change rules yet"));
        grid.appendChild(measure("Tempo / key", c.tempo + " BPM · " + c.key + " " + c.mode, "control settings"));
        grid.appendChild(measure("Duration", c.duration_s + " s", "arranged in bars"));
        grid.appendChild(measure("Instruments", c.instruments.join(", "), "additive synthesis"));
        grid.appendChild(measure("Vocal-range fit", c.use_vocal_range ? "On" : "Off", c.use_vocal_range ? "melody limited to your range" : "free melody range"));
        var note = $("genRatingNote");
        note.textContent = "";
        Array.prototype.slice.call(document.querySelectorAll("#genStars button")).forEach(function (b) { b.classList.remove("active"); });
        varBtn.disabled = false;
        toast("Generated a new piece (AI-generated).");
      })
      .catch(function (e) { done(); showError("genError", e.message); });
  }

  Array.prototype.slice.call(document.querySelectorAll("#genStars button")).forEach(function (b) {
    b.addEventListener("click", function () {
      if (!state.lastGen) return;
      var rating = Number(b.dataset.rating);
      api("/api/feedback", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "generation_rating", rating: rating, track: { id: state.lastGen.id, title: "Generated piece", genre: state.lastGen.controls.genre, instruments: state.lastGen.controls.instruments } })
      }).then(function (d) {
        state.profile = d.profile;
        Array.prototype.slice.call(document.querySelectorAll("#genStars button")).forEach(function (x) {
          x.classList.toggle("active", Number(x.dataset.rating) <= rating);
        });
        $("genRatingNote").textContent = "Saved rating " + rating + "/5 to history (not used for training).";
        toast("Rating saved.");
      }).catch(function (e) { showError("genError", e.message); });
    });
  });

  /* ───────────── Init ───────────── */
  loadStatus();
  loadProfile();
})();
