# MUSIC-AI — User Guide

This guide shows how to use the MUSIC-AI website and the live Studio.

## Links

| Page | Address |
|---|---|
| Project website | https://music-ai-enr0cu.freebuff.site/ |
| Live Studio (on Render) | https://music-ai-studio-9kkm.onrender.com/studio.html |
| Studio overview page | https://music-ai-enr0cu.freebuff.site/studio |

The project website and the live Studio run on different hosts.
Both show the same content and use the same theme.

**Good to know:** The Studio runs on a free Render server. The server sleeps
after 15 minutes with no visitors. The first visit after that can take about
1 minute to load. Open the Studio a few minutes before you show it, so it is
awake.

---

## 1. The project website

Open https://music-ai-enr0cu.freebuff.site/.

The top bar has links to each section of the page:

- **Overview** — what the three tools do and how they are linked.
- **Research** — why the project exists and what came before.
- **Capabilities** — what each module does and how confident it is.
- **Journeys** — example user stories.
- **Architecture** — the system design.
- **Input Module** — the provided input module and what it measures.
- **Evaluation** — what is measured and what comes next.
- **Roadmap** — the plan for later versions.
- **Documents** — the proposal and framework PDFs.
- **Studio overview** — a short page about the working Studio.
- **Live Studio ↗** — opens the live Studio in a new tab.

The page works on a phone and on a computer.
The button **Open the live Studio ↗** also opens the Studio.

---

## 2. Open the Studio

Open https://music-ai-studio-9kkm.onrender.com/studio.html.

The Studio has four tabs at the top:

1. **Singing Analysis** — analyze a singing take.
2. **Recommend** — get explained track suggestions.
3. **Generate** — make a short backing track.
4. **Profile** — see and control your saved data.

The **← Project site** button goes back to the project home page.
The box on the right shows if the server is online.
If it says the server is offline, wait a few seconds and reload the page.

---

## 3. Singing Analysis

This tool measures a singing take. It needs a WAV file, or you can use a ready example.

**Steps**

1. Pick an audio source:
   - Press **Choose or drop a WAV file** and select your file, or
   - Press **Use demo take** to load a short synthetic demo, or
   - Pick one of the three real vocal examples and press **Use real vocal example**.
2. Set **Tolerance** with the slider. The default is 30 cents. A note counts as
   in tune when it is inside this limit.
3. Optional: add a **reference WAV** (a melody or backing track). The Studio then
   compares your pitch and timing with it using DTW alignment.
4. Optional: tick **Save estimated range to my profile**. This saves your vocal
   range only, with your consent. You can delete it later.
5. Press **Analyze take**.

**File rules:** 16-bit or float WAV, up to 25 MB, mono or stereo.

**How to read the report**

- **Measured panel** — numbers from your audio: in-tune rate, mean deviation,
  estimated range, tessitura, notes detected, flat/sharp notes, vibrato proxy,
  voiced fraction, flat/sharp frames, and brightness.
- **Pitch chart** — your pitch over time, with the detected notes.
- **Detected notes table** — each note with start time, end time, deviation in
  cents, and status (in tolerance, flat, or sharp).
- **Interpretation panel** — cautious hypotheses, marked "lower confidence".
  Press **Agree** or **Disagree** to give feedback.
- **Provenance line** — which tracker and settings made the report.

**Tips**

- Record with headphones if you sing over a backing track.
- A quiet room helps. Noise and clipping lower the confidence.
- The interpretation is not a grade and not a medical test.

---

## 4. Recommend

This tool suggests tracks from an 18-track fictional catalogue. Each suggestion has a reason.

**Steps**

1. Choose **I feel** — how you feel now (for example calm or tired).
2. Choose **I want to** — how you want to feel (for example unwind or focus).
3. Choose **List size** (4, 6, or 8 tracks).
4. Set **Diversity** with the slider. A higher value gives more variety.
5. Optional: tick **Use my vocal range from the profile** if you saved a range.
6. Press **Recommend tracks**.

**On each track card**

- The title, genre, tempo, energy, and why it matched.
- A confidence badge.
- Four buttons: **More like this**, **Not for me**, **Too sad**, and
  **Block genre**.

Your button presses are saved as taste feedback in your profile.
They change the next suggestions. Nothing else learns from them.

---

## 5. Generate

This tool writes a short symbolic piece and renders it as audio.

**Steps**

1. Set the controls: **Mood**, **Genre**, **Key**, **Tempo** (50–160 BPM), and
   **Duration** (15–60 seconds).
2. Tick the **Instruments** you want: guitar, piano, strings, bass, drums,
   flute, or synth.
3. Optional: tick **Fit melody to my vocal range** if you saved a range.
4. Press **Generate piece**. It takes a few seconds.
5. Use the result:
   - Play the audio in the player.
   - Press **Download WAV** or **Download MIDI**.
   - Press **New variation** to make a new piece with the same settings.
   - Press **1–5** under **Rate this piece** to save a rating to your history.

Every result has an **AI-generated** label and a summary of its controls.
The generator is a rule-based symbolic composer. It is not a neural model.

---

## 6. Profile

Open the **Profile** tab to see what the Studio saved for you.

- **Vocal profile** — your saved vocal range, or a note that none is saved.
- **Taste profile** — genres and instruments you liked, and blocked genres.
- **Consents** — each consent is off by default. You can change each one.
  Voice synthesis is disabled by design (the Studio has no voice cloning).
- **Recent history** — your recent actions and ratings.

**Buttons**

- **Export profile (JSON)** — download your data.
- **Delete vocal range** — remove only your saved range.
- **Reset taste and blocks** — clear your taste feedback.
- **Delete history** — clear your recent history.
- **Delete all data** — remove your whole profile.

**Good to know:** Your profile is tied to this browser only, through a cookie.
There is no login. The profile is removed after 30 days with no activity.
On the free Render server, the disk is temporary. A restart or redeploy can
clear all profiles. That is normal.

---

## 7. Privacy and honest limits

- Your audio is analyzed in memory. It is not stored, unless you tick the box
  to save your vocal range.
- Generated WAV and MIDI files are deleted after 24 hours.
- Interpretations are low-confidence hypotheses, not facts.
- No medical, grading, or talent claims are made.
- The Studio does not include: trained neural models, onset detection, a
  licensed music catalogue, voice cloning, or user accounts.
- The three real demo clips come from vocadito (CC BY 4.0). The full dataset is
  not on the website.

---

## 8. Run the site on your own laptop (optional)

Use this as a backup for a demo without internet.

1. Install Python 3.9 or newer.
2. Open a terminal in the `music-ai-website-release` folder.
3. Install the packages:

   ```
   pip install -r requirements.txt
   ```

4. Start the server:

   ```
   python server.py --port 8123 --host 127.0.0.1
   ```

5. Open http://127.0.0.1:8123/studio.html in your browser.

---

## 9. Quick demo tour (about 3 minutes)

1. Open the project website. Show the Overview section and the live links.
2. Open the live Studio. Show that the server status says online.
3. **Singing Analysis** — press **Use demo take**, then **Analyze take**.
   Point to the Measured panel, the chart, and the Interpretation cards.
4. **Recommend** — keep the defaults and press **Recommend tracks**.
   Show one "why it matched" line and press **More like this**.
5. **Generate** — press **Generate piece**. Play a few seconds, then show the
   download buttons and the AI-generated label.
6. **Profile** — show the four cards and the consent controls.
7. Close with the limits: baseline models, fictional catalogue, honest labels.

---

## 10. Common problems

| Problem | What to do |
|---|---|
| The Studio takes long to load | The free server was asleep. Wait up to 1 minute. |
| The page looks old | Refresh the browser page. |
| My WAV file is not accepted | Use a 16-bit or float WAV file, up to 25 MB. |
| "Server offline" box shows | Wait a few seconds and reload. |
| My profile is empty after a new visit | The server restarted, or the 30-day limit passed. |
| No sound in the player | Check the browser tab is not muted and the volume is up. |
