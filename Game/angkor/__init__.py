"""
angkor/__init__.py
==================
Package initialiser — exposes the top-level public API.
"""

from angkor.exceptions import (
    AngkorError, AssetError, ImageLoadError, AudioLoadError,
    AudioError, MixerInitError, AudioPlaybackError,
    GameStateError, InvalidLevelError, InitError,
)
from angkor.audio    import AudioManager
from angkor          import constants
from angkor          import utils

__all__ = [
    "AngkorError", "AssetError", "ImageLoadError", "AudioLoadError",
    "AudioError",  "MixerInitError", "AudioPlaybackError",
    "GameStateError", "InvalidLevelError", "InitError",
    "AudioManager",
    "constants",
    "utils",
]
