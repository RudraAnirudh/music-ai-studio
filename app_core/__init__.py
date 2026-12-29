"""Application core for the MUSIC-AI functional demo.

This package wraps the provided ``musicai_input`` module with:
- analysis_core: real quality gate, YIN pitch tracking, DTW reference comparison
- recommender: content-based recommender over a small demo catalog
- generator: rule-based symbolic composer that writes WAV + MIDI

It is an educational prototype, not a trained neural system.
"""

__version__ = "0.2.0"
