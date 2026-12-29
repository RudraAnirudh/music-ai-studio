/* MUSIC-AI site interactions */
(function () {
  "use strict";

  /* Mobile navigation */
  var toggle = document.getElementById("navToggle");
  var nav = document.getElementById("siteNav");
  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      var open = nav.classList.toggle("open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
    nav.addEventListener("click", function (e) {
      if (e.target.tagName === "A") {
        nav.classList.remove("open");
        toggle.setAttribute("aria-expanded", "false");
      }
    });
  }

  /* Journey tabs */
  var tabs = Array.prototype.slice.call(document.querySelectorAll(".journey-tab"));
  function activateTab(tab) {
    tabs.forEach(function (t) {
      var panel = document.getElementById(t.dataset.target);
      var isActive = t === tab;
      t.classList.toggle("active", isActive);
      t.setAttribute("aria-selected", isActive ? "true" : "false");
      if (panel) {
        panel.hidden = !isActive;
        panel.classList.toggle("active", isActive);
        if (isActive) panel.classList.add("visible");
      }
    });
  }
  tabs.forEach(function (tab) {
    tab.addEventListener("click", function () { activateTab(tab); });
    tab.addEventListener("keydown", function (e) {
      var i = tabs.indexOf(tab);
      var next = null;
      if (e.key === "ArrowRight") next = tabs[(i + 1) % tabs.length];
      if (e.key === "ArrowLeft") next = tabs[(i - 1 + tabs.length) % tabs.length];
      if (next) {
        e.preventDefault();
        next.focus();
        activateTab(next);
      }
    });
  });

  /* Scroll reveal */
  var reveals = Array.prototype.slice.call(document.querySelectorAll(".reveal"));
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("visible");
          io.unobserve(entry.target);
        }
      });
    }, { threshold: 0.08, rootMargin: "0px 0px -30px 0px" });
    reveals.forEach(function (el) { io.observe(el); });
  } else {
    reveals.forEach(function (el) { el.classList.add("visible"); });
  }

  /* Mood picker demo — a small illustrative sample catalog in the page.
     It is not a live recommendation model. */
  var catalog = [
    { title: "Paper Lanterns", genre: "ambient folk", tags: ["calm", "warm", "slow"], energy: 2, valence: 6, tempo: 72, color: "linear-gradient(140deg,#3a2f86,#7b3f8f)", glyph: "♪" },
    { title: "Slow Tide", genre: "neo-classical", tags: ["calm", "focus", "acoustic"], energy: 1, valence: 5, tempo: 64, color: "linear-gradient(140deg,#1f4d6b,#3f7f8f)", glyph: "♫" },
    { title: "Gold Hour", genre: "indie pop", tags: ["happy", "lift", "warm"], energy: 7, valence: 8, tempo: 110, color: "linear-gradient(140deg,#8a4b1e,#d18a3a)", glyph: "♩" },
    { title: "Neon Steps", genre: "synthwave", tags: ["celebrate", "lift", "dance"], energy: 9, valence: 7, tempo: 122, color: "linear-gradient(140deg,#6a1e7a,#d14f8a)", glyph: "♬" },
    { title: "Quiet Room", genre: "lo-fi piano", tags: ["reflect", "calm", "focus"], energy: 2, valence: 4, tempo: 68, color: "linear-gradient(140deg,#2b3554,#4c6a8f)", glyph: "♭" },
    { title: "Rain on Glass", genre: "dream pop", tags: ["sad", "reflect", "calm"], energy: 3, valence: 3, tempo: 76, color: "linear-gradient(140deg,#2a3a6b,#5a4f8f)", glyph: "♮" },
    { title: "Morning Run", genre: "electro pop", tags: ["lift", "focus", "happy"], energy: 8, valence: 8, tempo: 118, color: "linear-gradient(140deg,#1e5b52,#4fae8f)", glyph: "♪" },
    { title: "Hearth", genre: "light folk", tags: ["warm", "reflect", "calm"], energy: 3, valence: 2 + 3, tempo: 88, color: "linear-gradient(140deg,#6b3f2a,#b07a4a)", glyph: "♫" },
    { title: "Cedar & Rain", genre: "world fusion", tags: ["focus", "reflect", "calm"], energy: 3, valence: 5, tempo: 80, color: "linear-gradient(140deg,#2f4a3a,#6f8f5a)", glyph: "♩" },
    { title: "Bright Signal", genre: "k-pop inspired", tags: ["celebrate", "lift", "happy"], energy: 9, valence: 9, tempo: 126, color: "linear-gradient(140deg,#7a2a5a,#f07a9a)", glyph: "♬" }
  ];

  var desiredMap = {
    unwind: { label: "unwind", energy: 2, valence: 5 },
    focus: { label: "focus", energy: 3, valence: 5 },
    lift: { label: "lift my mood", energy: 8, valence: 8 },
    reflect: { label: "reflect", energy: 2, valence: 4 },
    celebrate: { label: "celebrate", energy: 9, valence: 8 }
  };

  var currentMap = {
    tense: { label: "tense", energy: 7, valence: 3 },
    sad: { label: "sad", energy: 3, valence: 2 },
    tired: { label: "tired", energy: 2, valence: 4 },
    calm: { label: "calm", energy: 2, valence: 6 },
    happy: { label: "happy", energy: 7, valence: 8 }
  };

  var currentEl = document.getElementById("moodCurrent");
  var desiredEl = document.getElementById("moodDesired");
  var goBtn = document.getElementById("moodGo");
  var resultsEl = document.getElementById("moodResults");

  function score(track, desired) {
    var eGap = Math.abs(track.energy - desired.energy);
    var vGap = Math.abs(track.valence - desired.valence);
    var tagHit = track.tags.indexOf(desired.label) !== -1 ? 2 : 0;
    return tagHit - eGap * 0.35 - vGap * 0.25;
  }

  function render() {
    if (!currentEl || !desiredEl || !resultsEl) return;
    var current = currentMap[currentEl.value];
    var desired = desiredMap[desiredEl.value];
    var sameMood = currentEl.value === desiredEl.value;

    var scored = catalog.map(function (t, i) {
      return { track: t, score: score(t, desired), index: i };
    }).sort(function (a, b) { return b.score - a.score; });

    var top = scored.slice(0, 3);
    // Add one exploratory item: best fit outside the top three that is less obvious.
    var explore = scored.slice(3).find(function (s) {
      return s.track.tags.indexOf(desired.label) === -1;
    }) || scored[3];

    var picks = top.map(function (s) { return { s: s, explore: false }; });
    if (explore) picks.push({ s: explore, explore: true });

    resultsEl.innerHTML = "";
    picks.forEach(function (item) {
      var t = item.s.track;
      var conf = item.explore ? "mid" : (item.s.score >= 1.4 ? "high" : "mid");
      var li = document.createElement("li");
      li.className = "track";
      var art = document.createElement("span");
      art.className = "track-art";
      art.style.background = t.color;
      art.textContent = t.glyph;

      var info = document.createElement("div");
      var title = document.createElement("div");
      title.className = "track-title";
      title.textContent = t.title + " · " + t.genre;
      var why = document.createElement("p");
      why.className = "track-why";
      if (item.explore) {
        why.textContent = "Exploratory pick: " + t.tempo + " BPM, " + (t.energy <= 3 ? "lower energy" : "higher energy") +
          ", " + t.genre + " — outside your usual picks, included to widen variety.";
      } else {
        var eWord = t.energy <= 3 ? "low" : (t.energy <= 6 ? "medium" : "high");
        var vWord = t.valence <= 4 ? "lower" : (t.valence <= 6 ? "balanced" : "brighter");
        why.textContent = t.tempo + " BPM, " + eWord + " energy, " + vWord + " mood, " + t.genre +
          ". Chosen for “" + desired.label + "” from your stated mood" +
          (current && current.label !== desired.label ? " — you said you feel " + current.label + "." : ".");
      }
      info.appendChild(title);
      info.appendChild(why);

      var badges = document.createElement("div");
      badges.className = "track-badges";
      var b1 = document.createElement("span");
      b1.className = "badge " + (conf === "high" ? "badge-conf-high" : "badge-conf-mid");
      b1.textContent = conf === "high" ? "Confidence: high" : "Confidence: medium";
      badges.appendChild(b1);
      if (item.explore) {
        var b2 = document.createElement("span");
        b2.className = "badge badge-explore";
        b2.textContent = "Exploratory";
        badges.appendChild(b2);
      }

      li.appendChild(art);
      li.appendChild(info);
      li.appendChild(badges);
      resultsEl.appendChild(li);
    });

    if (sameMood) {
      var note = document.createElement("li");
      note.className = "track-why";
      note.style.padding = "4px 2px";
      note.textContent = "Your current and desired moods are the same. Try choosing a different desired state to see the mood shift.";
      resultsEl.appendChild(note);
    }
  }

  if (goBtn) goBtn.addEventListener("click", render);
  if (currentEl) currentEl.addEventListener("change", render);
  if (desiredEl) desiredEl.addEventListener("change", render);
})();
