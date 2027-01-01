# MUSIC-AI — project website, working studio, and paper draft

M.Tech Major Project · Geethanjali College of Engineering and Technology (GCET)
Presented by **Haripriya Dasaram** (25R11D5801) · Guide: **Dr. K Kamakshaiah**

Both pages use the "Midnight Ocean" colour theme, the note-and-ring logo (`favicon.svg`), and the 3D layer (`fx.css`, `fx.js`, `theme.css`).

## What is in this folder

| Path | What it is |
|---|---|
| `index.html` | Project proposal site (idea, research, capabilities, architecture, input module, evaluation, privacy, roadmap, documents) |
| `studio.html` | Working Studio: Singing Analysis, Recommend, Generate, Profile |
| `fx.css`, `fx.js` | 3D layer shared by both pages: floating music-note background, glass panels, small-card tilt on pointer move, magnetic buttons, scroll progress bar. Falls back to a static scene when the user prefers reduced motion |
| `theme.css` | "Midnight Ocean" colour palette for both pages: dark navy base with sky-blue, gold, mint, and coral accents; also sets dark browser controls for the audio player |
| `favicon.svg` | Note-and-ring logo, used as the browser tab icon on both pages |
| `LICENSES.md` | Short licence and attribution summary (project code, `musicai_input` MIT, vocadito CC BY 4.0) |
| `USER-GUIDE.md` | Step-by-step user guide for the project website and the Studio |
| `server.py` | Python server: static files + JSON API (no web framework needed); deploy-ready (reads `PORT`/`HOST`, per-browser profiles, output cleanup) |
| `app_core/` | Analysis pipeline, recommender, symbolic generator |
| `musicai_input/` | Provided input module copied from the ZIP (MIT): quality gate, trackers, metrics, licence gate, benchmark |
| `assets/` | The two project PDFs |
| `scripts/` | `smoke_test.py`, `api_test.py`, `run_experiments.py`, `run_audio_experiment.py`, `score_vocadito.py`, `compare_trackers.py`, `compare_trackers_synthetic.py`, `tune_voicing_thresholds.py`, `make_test_takes.py`, `make_guide.py`, `convert_to_wav.py` |
| `results/` | Experiment outputs used in the paper draft (synthetic checks, `audio_experiment/`, `vocadito_accuracy/`, `tracker_comparison/`, `tracker_comparison_synthetic/`, `tracker_tuning/`) |
| `paper/MUSIC-AI-paper-draft.md` | Paper draft with real results, limitations, and a pre-submission checklist |
| `data/` | Runtime data and recordings: per-browser profiles (`profiles/<id>.json`), generated WAV/MIDI outputs, test takes, own recordings (`recordings/`), and a local copy of vocadito (`vocadito/`); not served as source |
| `requirements.txt` | Python packages needed by the server and scripts (`numpy`, `pandas`, `scipy`) |

## Run it

Requirements: Python 3.9 or newer (tested on Python 3.11.9) with `numpy`, `pandas`, and `scipy`. Install them with:

```
pip install -r requirements.txt
```

The server no longer uses the removed `cgi` module, so newer Python versions work.

```
cd music-ai-website
python server.py --port 8123 --host 127.0.0.1
```

Open:
- Project site: http://127.0.0.1:8123/index.html
- Working studio: http://127.0.0.1:8123/studio.html

To test without a microphone, open the Studio and press **Use demo take**.

### Deploy on a Python host

- Start command: `python server.py` (after `pip install -r requirements.txt`).
- Set the environment variable `PORT` (most hosts do this for you). When a valid `PORT` is set and `HOST` is not set, the server binds to `0.0.0.0`. A missing, 0, or invalid `PORT` falls back to the local default `127.0.0.1:8123`. You can set `HOST` to override it, or pass `--host` and `--port` on the command line.
- Optional limits: `OUTPUT_RETENTION_HOURS` (default 24), `MAX_OUTPUT_FILES` (default 200), `PROFILE_RETENTION_DAYS` (default 30). Set a value to 0 to turn that limit off.
- Each browser gets its own profile through an `HttpOnly` cookie (`musicai_sid`), stored in `data/profiles/<id>.json`. The cookie gets the `Secure` flag when the host forwards `X-Forwarded-Proto: https`.
- Old generated WAV/MIDI files are deleted at server start, on `/api/status`, and before each new generation. Inactive browser profiles are deleted by age at server start and on `/api/status`.
- Simple in-memory rate limits apply per client (the first `X-Forwarded-For` address, or the direct connection address): Analyze 10 requests per 5 minutes, Generate 20 per 5 minutes, and profile writes (feedback, profile edit, profile delete) 60 per 5 minutes. A client over the limit gets HTTP 429 with `Retry-After` and a JSON error that says how long to wait. Read-only requests (recommend, profile view, status, pages) are not limited.
- Rate limit settings: `RATE_WINDOW_SECONDS` (default 300), `RATE_LIMIT_ANALYZE` (default 10), `RATE_LIMIT_GENERATE` (default 20), `RATE_LIMIT_PROFILE` (default 60). Set one to 0 to turn it off. Counters live in memory: they reset on restart and are not shared between worker processes. `X-Forwarded-For` is trusted, so a client that can reach the server directly can fake it; this is safe only behind the host's proxy.

## What works

- **Singing Analysis:** WAV upload, synthetic demo take, or a real vocal example from vocadito (CC BY 4.0), quality gate (length, silence, clipping, dynamic-range proxy), YIN pitch tracking, note segmentation, range/tessitura, flat/sharp notes at your chosen tolerance (default ±30 cents), vibrato proxy, pitch-contour chart, rule-based interpretations with Agree/Disagree feedback, optional reference WAV compared with DTW, optional save of range to profile (consent).
- **Recommend:** stated current and desired mood, list size, diversity slider, optional vocal-range filter from the profile, explanations built from real scoring features, confidence labels, exploratory slot, feedback buttons (More like this, Not for me, Too sad, Block genre) that update the local profile.
- **Generate:** mood, genre, key, tempo, duration, instruments, optional vocal-range fit. Produces WAV + MIDI downloads, audio player, AI-generated label, seed, control summary, New variation, and 1–5 rating saved to history.
- **Profile:** vocal range, learned taste bars, blocked genres, consents (all off by default; voice synthesis has no feature and its checkbox is disabled), history, export JSON, delete vocal range / taste / history / all data.
- **Index site:** full proposal content, both PDFs, and the illustrative mood-picker sample.

## Limits and defaults (match the code)

**Singing Analysis**
- Input: WAV only, mono or stereo, any sample rate (resampled to 22,050 Hz before analysis). The whole upload request (take plus optional reference) is limited to 25 MB. Bad or non-WAV files get a clear error.
- Quality gate: rejected if shorter than 1.0 s, silent (RMS below −50 dBFS), clipping on more than 1% of samples, or dynamic-range proxy below 12 dB. Analysis also fails if YIN finds fewer than 5 voiced frames (0.05 s).
- Pitch tracking: YIN baseline, 65–1100 Hz, 10 ms hop. A note needs at least 5 voiced frames (50 ms) with stable rounded pitch. The vibrato proxy uses notes of at least 0.25 s. Estimated range is the 5th–95th percentile of voiced frames (central 90%).
- Tolerance: default ±30 cents. Studio slider runs 10–150 cents in steps of 5. The API default is 30 and clamps values to 10–150. Notes and frames beyond the tolerance are flagged flat or sharp. Benchmark metrics in `results/` use the provided module's fixed ±50 cents, not the practice default.
- Optional reference comparison: DTW on log-pitch tracks, at most 600 frames per track. It reports mean absolute and signed pitch difference in cents, aligned voiced frames, diagonal fraction, and both durations. It does **not** measure timing lag or onset offsets, and onset detection is not implemented.
- Audio is kept in memory. Nothing is stored unless "Save estimated range to my profile" is checked; then only the range, source, and timestamp are saved.

**Recommend**
- Catalog: 18 fictional tracks with descriptors. No audio is streamed or played.
- Moods: current = tense, sad, tired, calm, happy, restless; desired = unwind, focus, lift, reflect, celebrate, sleep.
- List size: 4, 6, or 8 in the Studio (API accepts 1–10, clamped). Diversity: 0–1 (Studio step 0.05, default 0.30).
- Exploratory slot: exactly one, and only when the list size is 4 or more. It is labelled "Exploratory" and given medium confidence.
- Vocal-range filter: uses the saved range ±2 semitones. The Studio enables the checkbox only when a range is saved.

**Generate**
- Mood: warm, nostalgic, calm, bright, energetic, dark. Mood sets major or minor mode and the density and brightness rules.
- Genre: light folk, ambient, pop, cinematic, lo-fi. The genre name is saved in the result and shown in the control summary, but it does not change the composition rules yet.
- Tempo: 50–160 BPM (Studio slider step 2, default 90). Duration: 15–60 s in the Studio (API 10–60 s, default 30 s). Rendered length is rounded up to whole bars, so a requested 30 s at 90 BPM becomes 32 s.
- Key: C, D, E, F, G, A, B, F#, Bb, Eb in the Studio. Unknown keys fall back to C. Flat names are mapped to their sharp equivalents in the MIDI file.
- Instruments: guitar, piano, strings, bass, drums, flute, synth. At most 6 are used (the first 6 selected). The Studio asks for at least one; the API falls back to piano if the list is empty.
- Output: mono 16-bit WAV at 22,050 Hz plus a type-1 MIDI file with tempo, pad, bass (only if selected), and melody tracks. Drum sounds and instrument timbres exist only in the rendered WAV, not in the MIDI file.
- Seed: integer. If missing or null, the server picks a random seed. The same seed and controls give the same result. "New variation" uses a new seed each time.

**Profile and API**
- Stored per browser in `data/profiles/<id>.json`: taste weights, vocal range, blocked genres/artists, consents, and the last 50 history entries. The browser is identified by an `HttpOnly` cookie named `musicai_sid`.
- The profile is tied to that browser cookie, not to a verified account. Clearing cookies starts a new profile. Anyone who copies the cookie value can use that profile.
- Delete scopes: `all`, `taste`, `vocal`, `history` via `DELETE /api/profile?scope=...`. Delete acts on the requesting browser's profile only.
- JSON request bodies are limited to 2 MB. Old generated WAV/MIDI files in `data/outputs/` are removed after 24 hours or when more than 200 exist (both limits can be changed with environment variables).
- Consents are stored separately and are off by default. Voice synthesis has no feature in the code and its checkbox is disabled in the Studio.

## What is NOT implemented (be honest in the report)

- Trained CNN/LSTM/Transformer singing models (the proposal's research stage).
- Onset detection, timing-offset measurement, and teacher review/annotation tools.
- Neural music generation (Music Transformer / audio models). The Studio uses a **rule-based symbolic composer** as an honest baseline.
- Licensed music catalog and streaming. The recommender uses an **18-track fictional descriptor catalog**.
- Live pYIN and CREPE in the Studio. Both trackers were scored offline against vocadito (Section "Three-tracker comparison" below) and on synthetic tones (Section "Synthetic pitch-benchmark comparison" below), and their voicing thresholds were tuned on a dev/test split (Section "Voicing-threshold tuning" below), but the server installs only `numpy`, `pandas`, and `scipy`; it does not install `librosa`, `torch`, or `torchcrepe`.
- Voice cloning (excluded by design).
- Precision@K / Recall@K / NDCG and listening studies (need a licensed catalog and users).
- User accounts or login. Profiles use anonymous browser cookies. Rate limits are simple in-memory per-client counters, not account-based quotas or full abuse protection.

The site and paper state these limits clearly. Do not remove those statements before submission.

## Tests and experiments

```
python scripts/smoke_test.py          # core modules (no server needed)
python scripts/api_test.py            # HTTP API (server must be running)
python scripts/run_experiments.py     # rewrites synthetic results/
python scripts/run_audio_experiment.py --input data/vocadito/vocadito/Audio   # real-audio report (needs the vocadito copy)
python scripts/score_vocadito.py      # YIN accuracy vs vocadito F0 and note annotations
python scripts/compare_trackers.py    # YIN, pYIN, CREPE on the same 40 excerpts, with splits (needs librosa, torch, torchcrepe in a separate environment; --from-json rebuilds the report without rerunning)
python scripts/compare_trackers_synthetic.py  # YIN, pYIN, CREPE on the synthetic pitch data at five noise levels (same libraries)
python scripts/tune_voicing_thresholds.py  # pYIN/CREPE voicing thresholds on a singer-level dev/test split, plus repeated singer-level 5-fold cross-validation (20 repeats by default; same libraries; --reuse-raw reuses cached raw outputs)
cd ../musicai-input/musicai-input && PYTHONPATH=src python -m unittest discover -s tests
```

## Real-audio results on vocadito (open dataset)

The paper's real-audio baseline uses **vocadito** (v3): 40 short solo a cappella excerpts in 7 languages, with frame-level F0 and note annotations. The dataset is CC BY 4.0. The licence was checked on the Zenodo record on 2026-12-29 and recorded in `licences_verified.json`.

- Source: https://zenodo.org/records/5578807 (DOI 10.5281/zenodo.5578807, `vocadito.zip`, MD5 `dea40fd18f14d899643c4ba221b33a46`, 58.5 MB)
- Local copy: `data/vocadito/vocadito/Audio/`. Do not upload this folder to a public host; see `data/vocadito/README.md`.
- Report: `results/audio_experiment/report.md` and `report.json`.

Run: `python scripts/run_audio_experiment.py --input data/vocadito/vocadito/Audio`

Summary from the report: 40/40 passed the quality gate; mean in-tune rate at ±30 cents 0.557; mean absolute deviation 30.6 cents; mean vibrato proxy 25.7 cents; mean voiced fraction 0.623; mean analysis time 0.452 s.

These are descriptive YIN-baseline measurements on real singing, not accuracy scores. Accuracy against the dataset's F0 and note annotations is reported below. No DTW reference was used, because the excerpts have no common reference.

Three excerpts (`vocadito_10.wav`, `vocadito_11.wav`, `vocadito_14.wav`) are copied unmodified to `assets/audio/vocadito/` and used as the Studio's "Use real vocal example" clips. Attribution is in `assets/audio/vocadito/ATTRIBUTION.txt` (Bittner et al., 2021, CC BY 4.0).

## Accuracy against vocadito annotations

`python scripts/score_vocadito.py` scores the YIN baseline against the vocadito ground truth. Outputs are in `results/vocadito_accuracy/report.md` and `report.json`.

What is scored and how:
- Tracker: YIN baseline (`YinTracker`: 65–1100 Hz, 10 ms hop, threshold 0.15). Audio is decoded to mono 22,050 Hz, same as the Studio pipeline.
- F0 annotations: `Annotations/F0/<id>_f0.csv` (frame-level pitch; 0 = unvoiced, about 5.8 ms frames). Metrics use the provided `musicai_input.metrics.melody_metrics` (mir_eval.melody definitions). Each annotated frame is compared with the nearest estimated frame within 20 ms. **Tolerance: ±50 cents**, the fixed default of the provided metrics module, not the ±30-cent Studio practice default.
- Note annotations: `Annotations/Notes/<id>_notesA1.csv` and `notesA2.csv` are two annotators. Detected note segments from the Studio pipeline are matched one-to-one when onset differs by ≤50 ms and pitch differs by ≤50 cents. Note offset (duration) is not scored. A1 and A2 are reported separately because the annotators disagree.
- Values are macro means over the 40 excerpts with 95% bootstrap confidence intervals (2,000 resamples).

| Measure | Mean | 95% CI |
|---|---|---|
| Raw pitch accuracy (RPA, ±50 cents) | 0.876 | [0.852, 0.899] |
| Raw chroma accuracy (RCA, ±50 cents) | 0.887 | [0.865, 0.908] |
| Voicing recall | 0.904 | [0.882, 0.923] |
| Voicing false alarm | 0.076 | [0.059, 0.095] |
| Overall accuracy | 0.893 | [0.877, 0.908] |
| Mean absolute cents (frames where both are voiced) | 29.3 | [17.4, 45.1] |
| Note precision / recall / F1 vs annotator A1 | 0.629 / 0.662 / 0.641 | — |
| Note precision / recall / F1 vs annotator A2 | 0.550 / 0.683 / 0.604 | — |
| Matched-note mean absolute cents (A1 / A2) | 10.9 / 9.6 | — |

Note totals: 2,403 detected segments; matched 1,451 of 2,237 reference notes for A1 and 1,266 of 1,876 for A2.

How to read it: RPA 0.876 at ±50 cents is lower than the 0.985 on clean synthetic tones, as expected for real singing. RCA (0.887) is only slightly above RPA, so most remaining error is not octave folding. The frame mean absolute cents (29.3) is pulled up by 5 of 40 excerpts with large frame errors (median excerpt is 11.0 cents); matched-note errors are about 10–11 cents. These YIN numbers match the YIN column of the three-tracker report below. RPA uses voiced reference frames only; voicing false alarm is over unvoiced reference frames.

## Three-tracker comparison (YIN, pYIN, CREPE)

`python scripts/compare_trackers.py` scores three trackers on the same 40 excerpts with the same metrics and matching rules as above:
- **YIN baseline** (`YinTracker`: 65–1100 Hz, 10 ms hop, threshold 0.15).
- **pYIN** via `librosa.pyin` (frame_length 2048, 10 ms hop, 65–1100 Hz, default thresholds, voiced flag; librosa 0.11.0).
- **CREPE** full model via `torchcrepe` 0.0.24 (22,050 Hz input resampled to 16 kHz by torchcrepe, 10 ms hop, 65–1100 Hz, batch 512, Viterbi decoder; periodicity median filter 3, voiced when periodicity ≥ 0.21 and frame RMS ≥ −60 dBFS).

This script needs `librosa`, `torch`, and `torchcrepe`. The author ran it in an isolated virtual environment (CPU only: numpy 1.23.4, pandas 2.0.2, scipy 1.9.3, librosa 0.11.0, torch 2.16.0+cpu, torchcrepe 0.0.24). The Studio server does not install these packages and still uses YIN only. Outputs are in `results/tracker_comparison/report.md` and `report.json`; they are kept in the project folder, not in this release bundle.

| Measure | YIN | pYIN | CREPE |
|---|---|---|---|
| Raw pitch accuracy (RPA, ±50 cents) | 0.876 [0.852, 0.899] | 0.927 [0.915, 0.938] | 0.982 [0.978, 0.985] |
| Raw chroma accuracy (RCA, ±50 cents) | 0.887 [0.865, 0.908] | 0.928 [0.916, 0.939] | 0.983 [0.980, 0.986] |
| Voicing recall | 0.904 [0.882, 0.923] | 0.993 [0.990, 0.996] | 0.995 [0.993, 0.997] |
| Voicing false alarm | 0.076 [0.059, 0.095] | 0.482 [0.448, 0.517] | 0.338 [0.293, 0.383] |
| Overall accuracy | 0.893 [0.877, 0.908] | 0.790 [0.774, 0.805] | 0.877 [0.861, 0.892] |
| Mean absolute cents (both voiced) | 29.3 [17.4, 45.1] | 17.6 [15.1, 21.3] | 12.6 [11.6, 14.3] |
| Note precision / recall / F1 vs A1 | 0.629 / 0.662 / 0.641 | 0.697 / 0.633 / 0.660 | 0.564 / 0.715 / 0.626 |
| Note precision / recall / F1 vs A2 | 0.550 / 0.683 / 0.604 | 0.600 / 0.642 / 0.616 | 0.467 / 0.694 / 0.553 |
| Matched-note mean absolute cents (A1 / A2) | 10.9 / 9.6 | 10.5 / 9.5 | 12.8 / 12.1 |
| Matched / reference notes, total (A1 / A2) | 1,451 / 2,237 and 1,266 / 1,876 | 1,364 / 2,237 and 1,170 / 1,876 | 1,572 / 2,237 and 1,289 / 1,876 |
| Detected note segments | 2,403 | 1,978 | 2,886 |
| Mean analysis time per excerpt (s, CPU) | 0.30 | 10.89 | 60.92 |

Paired differences against YIN on the same 40 excerpts (mean [95% CI]): RPA +0.050 [0.032, 0.071] for pYIN and +0.106 [0.084, 0.129] for CREPE; voicing false alarm +0.405 [0.379, 0.433] for pYIN and +0.261 [0.228, 0.297] for CREPE; overall accuracy −0.104 [−0.122, −0.084] for pYIN and −0.017 [−0.037, 0.006] for CREPE. Only one note-level difference is clear: CREPE scores below YIN against annotator A2 (F1 −0.051 [−0.073, −0.025]).

Short reading: pYIN and CREPE track pitch more accurately, but they mark almost every frame as voiced, so their voicing false alarms rise sharply. Without threshold tuning, YIN is the best-balanced choice for the Studio and the fastest.

**Per-singer and per-language splits** (from `vocadito_metadata.csv`; same metrics, 95% bootstrap CI over the excerpts in the group): the report and `report.json` (`splits` key) give a split for each of the 29 singers and each language label. 21 singers have only one excerpt, so those groups show the value with no interval. Language groups as recorded: English 17, French 9, Tagalog 6, Catalan/Valencian 2, Mandarin 2, and one each for Spanish, French+English, Hawaiian+English, and `none`. RPA by language:

| Language (excerpts) | YIN | pYIN | CREPE |
|---|---|---|---|
| English (17) | 0.891 [0.853, 0.924] | 0.919 [0.904, 0.934] | 0.982 [0.976, 0.987] |
| French (9) | 0.886 [0.846, 0.921] | 0.926 [0.899, 0.947] | 0.979 [0.972, 0.985] |
| Tagalog (6) | 0.827 [0.765, 0.893] | 0.941 [0.923, 0.958] | 0.985 [0.982, 0.988] |
| Catalan/Valencian (2) | 0.891 [0.849, 0.934] | 0.911 [0.884, 0.937] | 0.975 [0.960, 0.990] |
| Mandarin (2) | 0.899 [0.897, 0.901] | 0.952 [0.945, 0.959] | 0.992 [0.992, 0.993] |

In every language group with at least two excerpts, and in all 8 multi-excerpt singer groups, CREPE has the highest RPA and pYIN has the highest voicing false-alarm rate. The groups are small, so singer effects cannot be separated from excerpt effects.

Options: `--trackers yin,pyin,crepe`, `--workers`, `--limit N`, `--out`, `--metadata` (default `<input>/vocadito_metadata.csv`), and `--from-json PATH` (rebuild `report.md` and `report.json` from an existing `report.json`, which adds the splits without rerunning the trackers).

## Synthetic pitch-benchmark comparison (YIN, pYIN, CREPE)

`python scripts/compare_trackers_synthetic.py` scores the same three trackers on the SyntheticDataset pitch data: 20 tones (seed 0) in five conditions (clean, 30, 20, 10, and 5 dB SNR). Metrics and the ±50-cent tolerance are the same as above. Outputs are in `results/tracker_comparison_synthetic/report.md` and `report.json`; they are kept in the project folder, not in this release bundle. The script needs the same extra packages (`librosa`, `torch`, `torchcrepe`) in a separate environment.

| Measure | YIN | pYIN | CREPE |
|---|---|---|---|
| Raw pitch accuracy (RPA, ±50 cents), clean → 5 dB | 0.985 / 0.982 / 0.975 / 0.938 / 0.008 | 1.000 / 1.000 / 1.000 / 1.000 / 0.999 | 1.000 / 1.000 / 1.000 / 1.000 / 0.999 |
| Voicing false alarm, clean → 5 dB | 0.088 / 0.082 / 0.051 / 0.000 / 0.000 | 0.374 / 0.372 / 0.358 / 0.314 / 0.251 | 0.188 / 0.190 / 0.171 / 0.116 / 0.075 |
| Overall accuracy, clean → 5 dB | 0.966 / 0.965 / 0.968 / 0.955 / 0.272 | 0.900 / 0.901 / 0.904 / 0.916 / 0.933 | 0.950 / 0.949 / 0.954 / 0.969 / 0.979 |
| Real-time factor (YIN / pYIN / CREPE, about) | 0.02 | 0.57 | 3.0 |

The report also gives 95% confidence intervals over the 20 samples, paired differences against YIN, and mean absolute cents. At 5 dB SNR, both pYIN and CREPE gain +0.992 RPA over YIN [0.989, 0.994]. The clean-condition YIN values match the benchmark table in `results/benchmark_yin_synthetic.*`.

Short reading: on clean and mildly noisy tones all three trackers are close, and YIN is the fastest. YIN fails at 5 dB SNR, while pYIN and CREPE hold their raw pitch accuracy. pYIN and CREPE mark more unvoiced frames as voiced (higher false alarm). This is a plumbing check of the comparison code, not evidence about real singing.

## Voicing-threshold tuning (pYIN, CREPE)

`python scripts/tune_voicing_thresholds.py` tunes one voicing threshold per tracker on a singer-level dev/test split of the 40 vocadito excerpts: odd singer numbers (15 singers, 22 excerpts) are the dev split, and even singer numbers (14 singers, 18 excerpts) are the test split. No singer is in both splits. pYIN is voiced when `voiced_prob ≥ threshold` (default: HMM voiced flag); CREPE is voiced when the median-filtered periodicity is ≥ threshold (default 0.21; the −60 dBFS silence gate is unchanged). On the dev split only, the script selects the threshold with the highest mean overall accuracy. It also runs repeated singer-level 5-fold cross-validation (20 repeats, seed 20270101): in each fold the threshold is selected on the other folds only, then scored on the held-out fold. Output is in `results/tracker_tuning/report.md` and `report.json`; it is kept in the project folder, not in this release bundle.

Selected on dev: pYIN `voiced_prob ≥ 0.05`; CREPE `periodicity ≥ 0.69`. On the held-out test split (18 excerpts, 14 singers):

| Measure (test split) | YIN | pYIN default | pYIN tuned | CREPE default | CREPE tuned |
|---|---|---|---|---|---|
| Raw pitch accuracy (RPA, ±50 cents) | 0.853 | 0.923 | 0.876 | 0.980 | 0.937 |
| Voicing recall | 0.886 | 0.992 | 0.921 | 0.995 | 0.943 |
| Voicing false alarm | 0.074 | 0.498 | 0.203 | 0.332 | 0.104 |
| Overall accuracy | 0.877 | 0.785 | 0.849 | 0.879 | 0.925 |

Paired differences on the test split (tuned − default, 18 excerpts): voicing false alarm −0.295 [−0.363, −0.233] for pYIN and −0.228 [−0.269, −0.189] for CREPE; RPA −0.047 and −0.043; overall accuracy +0.064 [0.047, 0.081] and +0.046 [0.029, 0.062]. Tuned CREPE is above YIN on the test split for RPA (+0.084 [0.052, 0.120]) and overall accuracy (+0.048 [0.027, 0.072]); tuned pYIN stays below YIN on overall accuracy (−0.028 [−0.049, −0.004]).

Repeated cross-validation: across the 100 folds per tracker, the selected threshold is pYIN median 0.05 (range 0.04–0.06) and CREPE median 0.69 (range 0.66–0.69). Mean test metrics over the 20 repeats: pYIN tuned false alarm 0.198, overall accuracy 0.860 (default 0.482 and 0.789); CREPE tuned false alarm 0.113, overall accuracy 0.927 (default 0.338 and 0.876). The tuned setting had lower false alarm and higher overall accuracy in all 20 repeats for both trackers; RPA fell in every repeat (pYIN −0.037, CREPE −0.036). The data are still only 40 excerpts from 29 singers. The raw tracker outputs are cached in `results/tracker_tuning/raw/`; after the first run, add `--reuse-raw` to rebuild the report without running pYIN and CREPE again. The script needs the same extra packages (`librosa`, `torch`, `torchcrepe`) in a separate environment.

## Real-recording experiment (your own WAV files)

To record your own consented takes, follow the kit in `data/recordings/README.md`:

1. Fill and sign `data/recordings/CONSENT_TEMPLATE.md` first. Use a singer code such as `S1`. Ask your guide and college about ethics clearance.
2. Make the guide melody: `python scripts/make_guide.py` (default C4–A4; add `--shift -12` for one octave lower). Listen to `data/recordings/guide/guide.wav`.
3. Record three takes (`take-S1-01`, `take-S1-02`, `take-S1-03`). Put WAV files directly in `data/recordings/`. For `.m4a`, `.mp3`, or other formats, put the originals in `data/raw_recordings/` and run `python scripts/convert_to_wav.py` (needs `ffmpeg`).
4. Run the report with the guide as reference: `python scripts/run_audio_experiment.py --input data/recordings --reference data/recordings/guide/guide.wav`.

Run the same singing analysis on your recordings and save a comparison report for the paper:

```
# analyze every .wav in a folder (or list WAV files directly)
python scripts/run_audio_experiment.py --input data/recordings
python scripts/run_audio_experiment.py --input take1.wav take2.wav --reference reference.wav
```

To check the report before you record your own singing, use the synthetic test takes in `data/test_recordings/`:

```
python scripts/run_audio_experiment.py --input data/test_recordings --reference data/test_recordings/reference/reference.wav
```

That folder has an in-tune take, a take with two flat notes, a heavy-noise take that fails the gate, a silent take that fails the gate, and a reference. See `data/test_recordings/README.md`. These files are synthetic checks only; do not report them as real-singing results. Recreate them with `python scripts/make_test_takes.py`.

Options: `--reference` (one reference WAV compared with every take by DTW), `--tolerance` (default 30 cents, clamped to 10–150), `--out` (default `results/audio_experiment/`). Folders are not searched recursively.

Output goes to `results/audio_experiment/`:

- `report.md` — summary, comparison table, and per-take details (quality gate result, measured values, first 10 detected notes, interpretations, optional DTW reference result)
- `report.json` — the same results as structured data, including all detected notes

Notes:
- WAV only, up to 25 MB per file. Files that fail the quality gate are listed with their reasons; the script keeps going.
- Every WAV in the input folder is analyzed as a take. Keep the reference WAV outside that folder, or list the take files explicitly.
- Audio is read in memory only. No audio is copied into the results folder.
- These are descriptive YIN-baseline measurements, not accuracy scores. The report says this too. Accuracy needs ground-truth pitch annotations for the same takes, plus consent and ethics approval for the recordings.
- The script does not need the Studio server.

## Public links and deploy bundles

- **Public project site (static):** https://music-ai-enr0cu.freebuff.site/ — proposal, PDFs, three attributed vocadito clips, and a Studio overview page.
- **Live Studio (Render, free):** https://music-ai-studio-9kkm.onrender.com/studio.html — the interactive Python Studio. The free host sleeps after 15 idle minutes; the first visit can take about one minute to wake.
- **Python-host upload copy:** `../music-ai-website-release/` (and `../music-ai-website-release.zip`) — contains the site, Studio, server, `app_core/`, `musicai_input/`, `assets/`, `requirements.txt`, `Procfile`, `render.yaml`, `.python-version`, and `.gitignore`. It has no `data/`, recordings, profiles, consent forms, dataset copy, results, or paper draft.
- For Render (free): upload the bundle to a GitHub repository, then use **New → Blueprint** with `render.yaml`. Full steps are in "Put the Studio online on Render (free)" below.

## Put the Studio online on Render (free)

Render runs the Python server for free (no card). Free instances have 512 MB RAM, 0.1 CPU, sleep after 15 minutes without visitors, and wake in about 1 minute. The free disk is temporary: profiles and generated files are lost on restart or redeploy. The upload copy is already ready (`../music-ai-website-release/` or `../music-ai-website-release.zip`); it has no `data/` folder, no recordings, and a `render.yaml` Blueprint file.

1. Sign in at https://github.com (free account). Create a new **public** repository, for example `music-ai-studio`. Do not add a README, `.gitignore`, or licence from the GitHub template (the bundle has its own).
2. Unzip `music-ai-website-release.zip`. Open the new repository and choose **Add file → Upload files**. Drag all files and folders **inside** the unzipped `music-ai-website-release` folder into the page (not the outer folder). The bundle has 44 files, below GitHub's 100-file browser limit. If the dot-files `.gitignore` and `.python-version` do not upload, the app still works; `render.yaml` sets the Python version. Click **Commit changes**.
   - Alternative with Git: run `git init`, `git add .`, `git commit -m "MUSIC-AI release"`, `git branch -M main`, `git remote add origin https://github.com/<your-user>/music-ai-studio.git`, `git push -u origin main` from inside the unzipped folder.
3. Sign in at https://dashboard.render.com with GitHub (the free plan needs no card).
4. Click **New → Blueprint**, connect the `music-ai-studio` repository, and click **Apply**. Render reads `render.yaml`: free plan, Python 3.11.9, build `pip install -r requirements.txt`, start `python server.py`, health check `/api/status`.
   - Manual set-up instead of Blueprint: **New → Web Service**, connect the repo, set Language to Python 3, Build Command `pip install -r requirements.txt`, Start Command `python server.py`, Instance Type **Free**, and add the environment variable `PYTHON_VERSION=3.11.9`. Leave `PORT` to Render.
5. Wait 2–4 minutes for the build. Open the service URL shown by Render (the current service is `https://music-ai-studio-9kkm.onrender.com`). The first visit after 15 idle minutes can take about 1 minute to wake.
6. Check the live Studio: open `/studio.html`, press **Use demo take**, run Recommend and Generate, then check Profile delete. `GET /api/status` should return JSON with `"ok": true`. To run the HTTP API test against the live server: `MUSICAI_TEST_URL=https://music-ai-studio-9kkm.onrender.com python scripts/api_test.py`. On a remote URL the test skips the expired-output cleanup check, because that check needs a shared local disk.
7. Do not add a `data/` folder to the repository. Everything private (recordings, consent forms, profiles, outputs, the vocadito dataset copy) stays out of the release bundle. Keep `assets/audio/vocadito/ATTRIBUTION.txt` with the three public demo clips.
8. The server has no login. Basic rate limits cover Analyze, Generate, and profile writes. Before sharing the link widely, review those limits and confirm with your guide and college that your name and roll number may be shown publicly. For persistent profiles, add a paid persistent disk later.

## Before you submit or publish

1. Read `paper/MUSIC-AI-paper-draft.md` — it has a checklist at the end.
2. Real-audio results on vocadito (CC BY 4.0) are in `results/audio_experiment/`, YIN accuracy is in `results/vocadito_accuracy/`, and the YIN/pYIN/CREPE comparison with per-singer and per-language splits is in `results/tracker_comparison/` (RPA 0.876, 0.927, 0.982 at ±50 cents). The synthetic three-tracker results are in `results/tracker_comparison_synthetic/`. Voicing-threshold tuning on a singer-level dev/test split is in `results/tracker_tuning/` (test false alarm 0.498 to 0.203 for pYIN, 0.332 to 0.104 for CREPE; repeated 5-fold cross-validation gave the same direction in all 20 repeats). Next: test the tuned thresholds on more singers, and add your own consented takes if allowed. Synthetic results alone are not enough for a paper.
3. Ask your guide (Dr. K Kamakshaiah) and the college for ethics/legal clearance for any voice recordings.
4. Citations in the paper draft were checked against publisher and proceedings pages on 29 December 2026. Add newer work if your guide recommends it, and follow the target venue's template.
5. I can write and run code, but I cannot submit or publish the paper for you. Publication needs peer review.
