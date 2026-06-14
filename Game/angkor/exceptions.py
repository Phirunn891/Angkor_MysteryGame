"""
angkor/exceptions.py
====================
Custom exception hierarchy for Angkor Mystery.

All game-specific errors derive from AngkorError so callers can
catch the entire family with a single `except AngkorError` clause
or handle sub-categories individually.
"""


class AngkorError(Exception):
    """Base exception for all Angkor Mystery errors."""


# ── Asset errors ──────────────────────────────────────────────────────────────
class AssetError(AngkorError):
    """Raised when a game asset cannot be found or loaded."""

class ImageLoadError(AssetError):
    """Raised when a sprite/image file fails to load."""
    def __init__(self, path: str, reason: str = ""):
        self.path   = path
        self.reason = reason
        msg = f"Cannot load image '{path}'"
        if reason:
            msg += f": {reason}"
        super().__init__(msg)

class AudioLoadError(AssetError):
    """Raised when an audio file fails to load or parse."""
    def __init__(self, path: str, reason: str = ""):
        self.path   = path
        self.reason = reason
        msg = f"Cannot load audio '{path}'"
        if reason:
            msg += f": {reason}"
        super().__init__(msg)


# ── Audio errors ──────────────────────────────────────────────────────────────
class AudioError(AngkorError):
    """Raised when the audio mixer fails to initialise or play."""

class MixerInitError(AudioError):
    """Raised when pygame.mixer.init() fails."""
    def __init__(self, reason: str = ""):
        super().__init__(f"Audio mixer failed to initialise: {reason}")

class AudioPlaybackError(AudioError):
    """Raised when a sound or music track fails to play."""
    def __init__(self, filename: str, reason: str = ""):
        super().__init__(f"Playback failed for '{filename}': {reason}")


# ── Game-state errors ─────────────────────────────────────────────────────────
class GameStateError(AngkorError):
    """Raised for invalid game-state transitions or corrupt state."""

class InvalidLevelError(GameStateError):
    """Raised when an unknown level number is requested."""
    def __init__(self, level: int):
        super().__init__(f"Level {level} does not exist.")


# ── Initialisation errors ─────────────────────────────────────────────────────
class InitError(AngkorError):
    """Raised when pygame or the display fails to initialise."""
    def __init__(self, reason: str = ""):
        super().__init__(f"Game initialisation failed: {reason}")
