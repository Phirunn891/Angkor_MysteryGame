"""
angkor/audio.py
===============
AudioManager singleton — safe BGM / SFX playback with full
exception handling via the custom exception hierarchy.
"""

import os
import pygame

from angkor.exceptions import AudioError, MixerInitError, AudioLoadError, AudioPlaybackError
from angkor import constants as C


class AudioManager:
    """
    Singleton audio controller.

    Raises:
        MixerInitError  – if pygame.mixer.init() fails (caught internally;
                          the manager simply disables itself gracefully).
        AudioLoadError  – logged but swallowed so missing SFX never crash.
        AudioPlaybackError – logged but swallowed.
    """

    _instance: "AudioManager | None" = None

    # ── Factory ───────────────────────────────────────────────────────────────
    @classmethod
    def get_instance(cls) -> "AudioManager":
        """Return the singleton, creating it on first call."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    # ── Init ──────────────────────────────────────────────────────────────────
    def __init__(self) -> None:
        self.enabled:     bool  = False
        self.sfx_cache:   dict  = {}
        self.current_bgm: str | None = None

        try:
            pygame.mixer.init()
            self.enabled = True
        except pygame.error as exc:
            # Convert to our domain exception and log, but do NOT crash.
            err = MixerInitError(str(exc))
            print(f"[AudioManager] WARNING — {err}  (game will run silently)")

    # ── BGM ───────────────────────────────────────────────────────────────────
    def play_bgm(self, filename: str, loops: int = -1) -> None:
        """
        Start looping background music.

        Args:
            filename: file name relative to Audio/bgm/ (or Audio/).
            loops:    number of extra repeats; -1 = infinite.

        Silently skips if audio is disabled or the file is missing.
        """
        if not self.enabled:
            return
        if self.current_bgm == filename:
            return  # already playing – avoid restart

        bgm_path = os.path.join(C.AUDIO_DIR, "bgm", filename)
        if not os.path.exists(bgm_path):
            bgm_path = os.path.join(C.AUDIO_DIR, filename)
        if not os.path.exists(bgm_path):
            self.stop_bgm()
            self.current_bgm = None
            return

        try:
            pygame.mixer.music.load(bgm_path)
            pygame.mixer.music.play(loops)
            self.current_bgm = filename
        except (pygame.error, AudioLoadError) as exc:
            err = AudioPlaybackError(filename, str(exc))
            print(f"[AudioManager] {err}")
            self.current_bgm = None

    def stop_bgm(self) -> None:
        """Stop any currently playing BGM."""
        if not self.enabled:
            return
        try:
            pygame.mixer.music.stop()
            self.current_bgm = None
        except pygame.error as exc:
            print(f"[AudioManager] stop_bgm error: {exc}")

    # ── SFX ───────────────────────────────────────────────────────────────────
    def play_sfx(self, filename: str) -> None:
        """
        Play a one-shot sound effect.

        Caches loaded Sound objects to avoid repeated disk I/O.
        Silently skips if the file is missing or audio is disabled.
        """
        if not self.enabled:
            return

        sound: pygame.mixer.Sound | None = self.sfx_cache.get(filename)

        if sound is None:
            sfx_path = os.path.join(C.AUDIO_DIR, "sfx", filename)
            if not os.path.exists(sfx_path):
                sfx_path = os.path.join(C.AUDIO_DIR, filename)
            if not os.path.exists(sfx_path):
                return  # file absent – not an error, just silent

            try:
                sound = pygame.mixer.Sound(sfx_path)
                self.sfx_cache[filename] = sound
            except (pygame.error, Exception) as exc:
                err = AudioLoadError(sfx_path, str(exc))
                print(f"[AudioManager] {err}")
                return

        try:
            sound.play()
        except pygame.error as exc:
            err = AudioPlaybackError(filename, str(exc))
            print(f"[AudioManager] {err}")
