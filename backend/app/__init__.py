"""AI IQ 300 backend.

numpy's OpenBLAS reserves memory for every processor thread the moment it is loaded: 363 MB on a 12-thread computer, 41 MB
with one (2026-12-23). The app itself only resamples sound with it. The variable is set for the load alone, so programs
the agents start are not limited by it.
"""
import os as _os

if not _os.environ.get("OPENBLAS_NUM_THREADS"):
    _os.environ["OPENBLAS_NUM_THREADS"] = "1"
    try:
        import numpy as _np  # noqa: F401
    except ImportError:
        pass
    finally:
        _os.environ.pop("OPENBLAS_NUM_THREADS", None)
