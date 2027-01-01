# Licences and attribution — MUSIC-AI release bundle

This is a short summary for the release folder (`music-ai-website-release/`).
I am not a lawyer. Confirm this list with your guide or college before publication.

## Project code and documents

- `app_core/`, `server.py`, `studio.js`, `script.js`, `fx.js`, the HTML/CSS files,
  and the project PDFs in `assets/` are the author's own work.
- These prototype files do **not** yet include a `LICENSE` file. Add one
  (for example MIT) before a public release; check the choice with your guide.
  See paper Section 4.4.

## Third-party components

| Item | Where | Licence | Notes |
|---|---|---|---|
| `musicai_input` (provided input module) | `musicai_input/` | MIT | Its `LICENSE` file is kept in that folder. |
| vocadito demo clips (3 WAV files) | `assets/audio/vocadito/` | CC BY 4.0 | Copied unmodified from vocadito v3. Full attribution is in `assets/audio/vocadito/ATTRIBUTION.txt`. |
| NumPy, pandas, SciPy | `requirements.txt` | BSD-3-Clause | Runtime dependencies of the server. |

The functional catalogue (18 tracks) and the demo take are original
synthetic/fictional content made for this project.

## vocadito attribution (CC BY 4.0)

R. M. Bittner, K. Pasalo, J. J. Bosch, G. Meseguer-Brocal, and D. Rubinstein,
"vocadito: A dataset of solo vocals with f0, note, and lyric annotations,"
arXiv:2110.05580, 2021. Dataset: Zenodo, doi:10.5281/zenodo.5578807.
Licence: Creative Commons Attribution 4.0 International
(https://creativecommons.org/licenses/by/4.0/). Checked on 2026-12-29 and
recorded in `licences_verified.json`.

Only three short excerpts are in this bundle. The full vocadito dataset is
**not** included and must not be uploaded to a public host.

## Offline-only tools (not installed on the server)

librosa (ISC) and torchcrepe (MIT) were used only in an isolated environment for
the offline pYIN/CREPE comparisons in the paper. The deployed Studio installs
only NumPy, pandas, and SciPy.
