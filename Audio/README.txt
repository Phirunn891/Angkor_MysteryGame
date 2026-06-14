Angkor Mystery Game Audio Assets Folder
========================================

Please place your audio files here. The game loads all audio assets safely. If any files are missing, the game will play silently without crashing.

Directory Structure
-------------------
1. bgm/ (Background Music)
   - menu_bgm.mp3       : Played on the main menu screen.
   - jungle_bgm.mp3     : Played during gameplay in Levels 1 to 3.
   - boss_bgm.mp3       : Played during boss encounters in Levels 4 to 6.
   - gameover_bgm.mp3   : Played when the player dies.
   - victory_bgm.mp3    : Played when completing a level.

2. sfx/ (Sound Effects)
   - player_attack.wav  : Played when the player does a basic attack.
   - player_skill.wav   : Played when using offensive skills (E or Q).
   - player_heal.wav    : Played when using the Healing Aura skill (X).
   - player_hit.wav     : Played when the player takes damage.
   - minion_attack.wav  : Played when a minion attacks or grunts.
   - boss_attack.wav    : Played when a boss performs an attack.
   - hit.wav            : Played when enemies or bosses take damage.
   - pickup.wav         : Played when picking up farm items.


========================================================================
AUDIO GUIDELINES & SPECIFICATIONS
========================================================================

To ensure the best compatibility with Pygame (SDL mixer), please follow these guidelines when creating or formatting your audio files:

1. Recommended File Formats
   - Background Music (BGM): Use .mp3 or .ogg formats to keep file sizes small.
   - Sound Effects (SFX): Use .wav format for fast loading and low latency.

2. Audio Specifications (Format Settings)
   - BGM: Stereo, 44.1 kHz, 128 kbps to 192 kbps bitrate.
   - SFX: Mono or Stereo, 44.1 kHz sample rate, 16-bit PCM (standard WAV).
   *Note: Avoid 24-bit or 32-bit float WAV files, as Pygame sometimes fails to load them.*

3. Free Royalty-Free Audio Resources
   If you need to find sound effects or background music, here are some great free websites:
   - SFX: 
     * OpenGameArt (https://opengameart.org) - Search for "slash", "hit", "growl", "magic".
     * Freesound (https://freesound.org) - Huge library of real-world and fantasy sounds.
     * Soniss (https://soniss.com/gameaudioarchive) - Massive high-quality game audio bundles.
   - Music (BGM):
     * Incompetech (https://incompetech.com) - High-quality cinematic/jungle music.
     * OpenGameArt (https://opengameart.org) - Search under "Music" category.

4. Free Tools to Edit or Convert Audio
   If your sound files are in the wrong format (like .m4a) or have high bitrates, you can convert them:
   - Audacity (Free desktop software): Open the file, click File -> Export -> Export as WAV (choose "WAV (Microsoft) signed 16-bit PCM").
   - Online Converters: Use free online conversion sites like "Audio-Convert" or "CloudConvert" to convert your files directly to MP3 or WAV (16-bit).

5. Testing Your Audio
   - Simply put the files in the corresponding folders (`Audio/bgm/` and `Audio/sfx/`).
   - Run the game: `python Game/angkor_mystery_phase1.py`
   - If a file has an incompatible format, check your terminal output — the game will print a safe warning message detailing the error instead of crashing.
