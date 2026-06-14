"""
Angkor Mystery — Audio Generator
Synthesizes all BGM and SFX for the game using pure Python math.
Generates:
  bgm/ : menu_bgm.mp3 (as .wav), jungle_bgm.wav, boss_bgm.wav,
         gameover_bgm.wav, victory_bgm.wav
  sfx/ : player_attack.wav, player_skill.wav, player_heal.wav,
         player_hit.wav, minion_attack.wav, boss_attack.wav,
         hit.wav, pickup.wav
"""

import wave
import struct
import math
import os
import random

SAMPLE_RATE = 44100
CHANNELS    = 2     # stereo
BIT_DEPTH   = 16
MAX_AMP     = 32767

ROOT = os.path.dirname(os.path.abspath(__file__))
BGM_DIR = os.path.join(ROOT, "bgm")
SFX_DIR = os.path.join(ROOT, "sfx")
os.makedirs(BGM_DIR, exist_ok=True)
os.makedirs(SFX_DIR, exist_ok=True)


# ─────────────────────────────────────────────────────────────────────────────
# Core helpers
# ─────────────────────────────────────────────────────────────────────────────
def clamp(v):
    return max(-MAX_AMP, min(MAX_AMP, int(v)))

def write_wav(path, samples, sr=SAMPLE_RATE, ch=CHANNELS):
    """Write a list of float samples (range ±1.0) to a 16-bit stereo WAV."""
    with wave.open(path, 'w') as wf:
        wf.setnchannels(ch)
        wf.setsampwidth(2)   # 16-bit
        wf.setframerate(sr)
        data = bytearray()
        for s in samples:
            val = clamp(s * MAX_AMP)
            packed = struct.pack('<h', val)
            for _ in range(ch):
                data.extend(packed)
        wf.writeframes(bytes(data))
    print(f"  [OK] {os.path.basename(path)}")


def silence(duration, sr=SAMPLE_RATE):
    return [0.0] * int(duration * sr)

def mix(*tracks):
    """Mix multiple sample lists, normalising to avoid clipping."""
    length = max(len(t) for t in tracks)
    out = [0.0] * length
    for t in tracks:
        for i, s in enumerate(t):
            out[i] += s
    peak = max(abs(x) for x in out) or 1.0
    if peak > 0.95:
        out = [x / peak * 0.95 for x in out]
    return out

def append(*tracks):
    out = []
    for t in tracks:
        out.extend(t)
    return out

def fade(samples, fade_in=0.0, fade_out=0.0, sr=SAMPLE_RATE):
    n = len(samples)
    fi = int(fade_in * sr)
    fo = int(fade_out * sr)
    out = list(samples)
    for i in range(min(fi, n)):
        out[i] *= i / fi
    for i in range(min(fo, n)):
        idx = n - 1 - i
        out[idx] *= i / fo
    return out

def repeat(samples, times):
    return samples * times

def volume(samples, gain):
    return [s * gain for s in samples]


# ─────────────────────────────────────────────────────────────────────────────
# Oscillators
# ─────────────────────────────────────────────────────────────────────────────
def sine(freq, dur, amp=0.5, phase=0.0, sr=SAMPLE_RATE):
    n = int(dur * sr)
    return [amp * math.sin(2 * math.pi * freq * i / sr + phase) for i in range(n)]

def square(freq, dur, amp=0.4, duty=0.5, sr=SAMPLE_RATE):
    n = int(dur * sr)
    period = sr / freq
    return [amp if (i % period) / period < duty else -amp for i in range(n)]

def sawtooth(freq, dur, amp=0.35, sr=SAMPLE_RATE):
    n = int(dur * sr)
    period = sr / freq
    return [amp * (2 * ((i % period) / period) - 1) for i in range(n)]

def triangle(freq, dur, amp=0.45, sr=SAMPLE_RATE):
    n = int(dur * sr)
    period = sr / freq
    return [amp * (1 - 4 * abs(((i % period) / period) - 0.5)) for i in range(n)]

def noise(dur, amp=0.15, sr=SAMPLE_RATE):
    n = int(dur * sr)
    rng = random.Random(0)
    return [amp * (rng.random() * 2 - 1) for _ in range(n)]


# ─────────────────────────────────────────────────────────────────────────────
# Envelopes & filters
# ─────────────────────────────────────────────────────────────────────────────
def adsr(samples, attack, decay, sustain_level, release, sr=SAMPLE_RATE):
    """Apply ADSR envelope (times in seconds)."""
    n   = len(samples)
    a   = int(attack  * sr)
    d   = int(decay   * sr)
    rel = int(release * sr)
    s   = max(0, n - a - d - rel)
    out = []
    for i in range(n):
        if i < a:
            env = i / max(a, 1)
        elif i < a + d:
            env = 1.0 - (i - a) / max(d, 1) * (1 - sustain_level)
        elif i < a + d + s:
            env = sustain_level
        else:
            env = sustain_level * (1 - (i - a - d - s) / max(rel, 1))
        out.append(samples[i] * max(0.0, env))
    return out

def lowpass(samples, cutoff=0.2):
    """Simple one-pole lowpass (cutoff 0→1, fraction of Nyquist)."""
    out = [0.0] * len(samples)
    y = 0.0
    for i, x in enumerate(samples):
        y += cutoff * (x - y)
        out[i] = y
    return out

def vibrato(samples, rate=5.5, depth=0.015, sr=SAMPLE_RATE):
    """Apply vibrato by modulating playback phase (simple pitch wobble via ring)."""
    n = len(samples)
    out = []
    for i in range(n):
        mod = 1.0 + depth * math.sin(2 * math.pi * rate * i / sr)
        j = int(i * mod) % n
        out.append(samples[j])
    return out


# ─────────────────────────────────────────────────────────────────────────────
# Music helpers — pentatonic & Khmer-inspired scales
# ─────────────────────────────────────────────────────────────────────────────
def note_freq(note_name):
    """Return frequency from note like 'A4', 'C3', 'G#5' etc."""
    NOTES = {'C':0,'C#':1,'Db':1,'D':2,'D#':3,'Eb':3,'E':4,'F':5,
             'F#':6,'Gb':6,'G':7,'G#':8,'Ab':8,'A':9,'A#':10,'Bb':10,'B':11}
    if len(note_name) >= 3 and note_name[1] in '#b':
        name, octave = note_name[:2], int(note_name[2:])
    else:
        name, octave = note_name[0], int(note_name[1:])
    semitones = NOTES[name] + (octave + 1) * 12
    return 440.0 * (2 ** ((semitones - 69) / 12))

def melody_track(melody, osc=sine, amp=0.35, sr=SAMPLE_RATE):
    """
    melody = list of (note_name|None, duration_beats, bpm)
    Returns concatenated sample list.
    """
    out = []
    for item in melody:
        if len(item) == 3:
            note, beats, bpm = item
        else:
            note, beats = item[:2]
            bpm = 120
        dur = beats * 60 / bpm
        if note is None:
            out.extend(silence(dur, sr))
        else:
            freq = note_freq(note)
            s = osc(freq, dur, amp, sr=sr)
            s = adsr(s, min(0.02, dur*0.1), min(0.05, dur*0.2), 0.6, min(0.08, dur*0.3), sr)
            out.extend(s)
    return out

def chord(notes, dur, osc=sine, amp=0.25, bpm=80, sr=SAMPLE_RATE):
    beat_dur = dur * 60 / bpm
    tracks = [osc(note_freq(n), beat_dur, amp, sr=sr) for n in notes]
    m = mix(*tracks)
    return adsr(m, 0.03, 0.1, 0.55, 0.15, sr)


# ─────────────────────────────────────────────────────────────────────────────
# ██  BGM 1 — MENU  (mysterious, exotic, contemplative)
#     Pentatonic flute-like melody over a slow pad chord
# ─────────────────────────────────────────────────────────────────────────────
def gen_menu_bgm():
    print("Generating menu_bgm.wav ...")
    bpm = 72

    # Slow pad chords (Aeolian / Am feel, Khmer-style pentatonic)
    pad_notes = [
        (['A3','C4','E4'],   4),
        (['G3','B3','D4'],   4),
        (['F3','A3','C4'],   4),
        (['E3','G3','B3'],   4),
    ] * 3

    pad = []
    for (ns, beats) in pad_notes:
        pad.extend(chord(ns, beats, osc=triangle, amp=0.18, bpm=bpm))

    # Flute melody (sine with vibrato)  — Khmer pentatonic: A C D E G
    pent = [
        ('A4', 2, bpm), ('C5', 1, bpm), ('D5', 1, bpm),
        ('E5', 2, bpm), ('D5', 1, bpm), ('C5', 1, bpm),
        ('A4', 2, bpm), (None, 2, bpm),
        ('G4', 1, bpm), ('A4', 1, bpm), ('C5', 2, bpm),
        ('D5', 1, bpm), ('E5', 1, bpm), ('D5', 2, bpm),
        ('C5', 1, bpm), ('A4', 1, bpm), ('G4', 2, bpm),
        (None, 2, bpm),
        ('E5', 2, bpm), ('D5', 1, bpm), ('C5', 1, bpm),
        ('A4', 2, bpm), ('G4', 2, bpm),
        ('A4', 4, bpm), (None, 4, bpm),
    ]
    mel = melody_track(pent, osc=sine, amp=0.45)
    mel = vibrato(mel, rate=5.0, depth=0.012)

    # Sub bass drone (A2)
    bass_dur = len(pad) / SAMPLE_RATE
    bass = sine(note_freq('A2'), bass_dur, amp=0.12)
    bass = lowpass(bass, 0.08)

    # Repeat for full loop length
    loop_len = min(len(pad), len(mel))
    pad  = pad[:loop_len]
    mel  = mel[:loop_len]
    bass = bass[:loop_len]

    out = mix(pad, mel, bass)
    out = fade(out, fade_in=0.8, fade_out=2.0)
    write_wav(os.path.join(BGM_DIR, "menu_bgm.wav"), out)


# ─────────────────────────────────────────────────────────────────────────────
# ██  BGM 2 — JUNGLE  (adventurous, rhythmic, tribal drums feel)
# ─────────────────────────────────────────────────────────────────────────────
def gen_jungle_bgm():
    print("Generating jungle_bgm.wav ...")
    bpm = 110
    beat = 60 / bpm

    # Percussion pattern: bass hit + snare
    def bass_hit(dur=0.12):
        s = sine(55, dur, amp=0.8)
        s = adsr(s, 0.002, 0.08, 0.0, 0.03)
        s = lowpass(s, 0.15)
        return s

    def snare_hit(dur=0.10):
        s = mix(noise(dur, amp=0.5), sine(200, dur, amp=0.3))
        s = adsr(s, 0.001, 0.06, 0.0, 0.04)
        return s

    def hihat(dur=0.06):
        s = noise(dur, amp=0.15)
        s = adsr(s, 0.001, 0.04, 0.0, 0.02)
        return s

    # Build 8-beat percussion pattern
    def perc_bar():
        # B = bass, s = snare, h = hihat, . = rest
        pattern = [
            bass_hit(), hihat(), hihat(), snare_hit(),
            hihat(),   bass_hit(), hihat(), snare_hit(),
        ]
        return append(*[append(p, silence(beat - len(p)/SAMPLE_RATE)) for p in pattern])

    perc = repeat(perc_bar(), 12)

    # Melody — pentatonic minor (A C D E G) in quick notes
    mel_notes = [
        ('A4',0.5,bpm),('C5',0.5,bpm),('D5',1,bpm),('E5',0.5,bpm),('G5',0.5,bpm),
        ('E5',1,bpm),('D5',0.5,bpm),('C5',0.5,bpm),
        ('A4',1,bpm),(None,1,bpm),
        ('G4',0.5,bpm),('A4',0.5,bpm),('C5',1,bpm),
        ('D5',0.5,bpm),('E5',0.5,bpm),('D5',1,bpm),(None,1,bpm),
        ('C5',0.5,bpm),('A4',0.5,bpm),('G4',1,bpm),
        ('A4',0.5,bpm),('C5',0.5,bpm),('E5',2,bpm),(None,2,bpm),
    ]
    mel = melody_track(mel_notes, osc=square, amp=0.3)

    # Pad chord
    pad_notes = [
        (['A3','E4'],4),(['C4','G4'],4),(['D4','A4'],4),(['E3','B3'],4),
    ] * 3
    pad = []
    for (ns, b) in pad_notes:
        pad.extend(chord(ns, b, osc=triangle, amp=0.12, bpm=bpm))

    loop_len = min(len(perc), len(mel), len(pad))
    out = mix(perc[:loop_len], mel[:loop_len], pad[:loop_len])
    out = fade(out, 0.5, 2.0)
    write_wav(os.path.join(BGM_DIR, "jungle_bgm.wav"), out)


# ─────────────────────────────────────────────────────────────────────────────
# ██  BGM 3 — BOSS  (intense, heavy, dark — driving momentum)
# ─────────────────────────────────────────────────────────────────────────────
def gen_boss_bgm():
    print("Generating boss_bgm.wav ...")
    bpm = 140
    beat = 60 / bpm

    def kick(dur=0.18):
        s = sine(80, dur, amp=1.0)
        s = adsr(s, 0.001, 0.12, 0.0, 0.06)
        return lowpass(s, 0.2)

    def snare(dur=0.12):
        s = mix(noise(dur, amp=0.7), sine(180, dur, amp=0.4))
        return adsr(s, 0.001, 0.07, 0.0, 0.05)

    def crash(dur=0.25):
        s = noise(dur, amp=0.25)
        return adsr(s, 0.001, 0.2, 0.0, 0.05)

    def bar():
        seq = [kick,crash,snare,crash,kick,crash,snare,crash]
        parts = [fn() for fn in seq]
        return append(*[append(p, silence(beat - len(p)/SAMPLE_RATE)) for p in parts])

    perc = repeat(bar(), 14)

    # Heavy ostinato bass line (low sawtooth)
    bass_notes = [
        ('A2',0.5,bpm),('A2',0.5,bpm),('C3',0.5,bpm),('A2',0.5,bpm),
        ('G2',0.5,bpm),('G2',0.5,bpm),('F2',0.5,bpm),('E2',1,bpm),
    ] * 7
    bass = melody_track(bass_notes, osc=sawtooth, amp=0.45)
    bass = lowpass(bass, 0.25)

    # Tension chord stabs
    stab_notes = [
        (['A3','C4','Eb4'], 0.5, bpm), (None, 1.5, bpm),
        (['G3','Bb3','D4'], 0.5, bpm), (None, 1.5, bpm),
        (['F3','Ab3','C4'], 0.5, bpm), (None, 1.5, bpm),
        (['E3','G3','B3'],  1.0, bpm), (None, 1.0, bpm),
    ] * 7
    stabs = []
    for item in stab_notes:
        ns, beats, b = item
        if ns is None:
            stabs.extend(silence(beats * 60 / b))
        else:
            stabs.extend(chord(ns, beats, osc=square, amp=0.3, bpm=b))

    loop_len = min(len(perc), len(bass), len(stabs))
    out = mix(perc[:loop_len], bass[:loop_len], stabs[:loop_len])
    out = fade(out, 0.3, 2.5)
    write_wav(os.path.join(BGM_DIR, "boss_bgm.wav"), out)


# ─────────────────────────────────────────────────────────────────────────────
# ██  BGM 4 — GAME OVER  (somber, descending, minor, short loop)
# ─────────────────────────────────────────────────────────────────────────────
def gen_gameover_bgm():
    print("Generating gameover_bgm.wav ...")
    bpm = 52
    desc = [
        ('A4', 2, bpm), ('G4', 2, bpm), ('F4', 2, bpm),
        ('E4', 2, bpm), ('D4', 2, bpm), ('C4', 2, bpm),
        ('B3', 2, bpm), ('A3', 4, bpm),
    ]
    mel = melody_track(desc, osc=sine, amp=0.5)
    mel = vibrato(mel, rate=3.5, depth=0.008)

    chords = [
        (['A3','C4','E4'],  2, bpm),
        (['G3','Bb3','D4'], 2, bpm),
        (['F3','A3','C4'],  2, bpm),
        (['E3','G3','B3'],  2, bpm),
        (['D3','F3','A3'],  2, bpm),
        (['C3','E3','G3'],  2, bpm),
        (['B2','D3','F3'],  2, bpm),
        (['A2','C3','E3'],  4, bpm),
    ]
    pad = []
    for ns, b, tempo in chords:
        pad.extend(chord(ns, b, osc=triangle, amp=0.2, bpm=tempo))

    loop_len = min(len(mel), len(pad))
    out = mix(mel[:loop_len], pad[:loop_len])
    out = fade(out, 1.0, 3.0)
    write_wav(os.path.join(BGM_DIR, "gameover_bgm.wav"), out)


# ─────────────────────────────────────────────────────────────────────────────
# ██  BGM 5 — VICTORY  (triumphant, ascending fanfare, uplifting)
# ─────────────────────────────────────────────────────────────────────────────
def gen_victory_bgm():
    print("Generating victory_bgm.wav ...")
    bpm = 120

    fanfare = [
        ('C4', 0.25, bpm), ('E4', 0.25, bpm), ('G4', 0.25, bpm), ('C5', 0.75, bpm),
        (None, 0.5,  bpm),
        ('C4', 0.25, bpm), ('E4', 0.25, bpm), ('G4', 0.25, bpm), ('E5', 0.75, bpm),
        (None, 0.5,  bpm),
        ('C5', 0.5,  bpm), ('B4', 0.25, bpm), ('A4', 0.25, bpm),
        ('G4', 0.5,  bpm), ('F4', 0.25, bpm), ('E4', 0.25, bpm),
        ('D4', 0.5,  bpm), ('C4', 0.5,  bpm),
        (None, 0.5,  bpm),
        ('G4', 0.5,  bpm), ('A4', 0.5,  bpm), ('G4', 0.5,  bpm), ('E4', 0.5,  bpm),
        ('C4', 1.0,  bpm), (None, 1.0,  bpm),
    ]
    mel = melody_track(fanfare, osc=triangle, amp=0.55)

    # Triumphant chords
    chords = [
        (['C4','E4','G4'], 1, bpm),
        (['F3','A3','C4'], 1, bpm),
        (['G3','B3','D4'], 1, bpm),
        (['C4','E4','G4'], 2, bpm),
    ] * 3
    pad = []
    for ns, b, tempo in chords:
        pad.extend(chord(ns, b, osc=square, amp=0.22, bpm=tempo))

    loop_len = min(len(mel), len(pad))
    out = mix(mel[:loop_len], pad[:loop_len])
    out = fade(out, 0.1, 2.0)
    write_wav(os.path.join(BGM_DIR, "victory_bgm.wav"), out)


# ─────────────────────────────────────────────────────────────────────────────
# ██  SFX  —  all sound effects
# ─────────────────────────────────────────────────────────────────────────────
def gen_sfx():
    print("Generating SFX ...")

    # -- player_attack.wav : sharp sword whoosh + metallic ring
    def player_attack():
        dur = 0.22
        # Whoosh (noise swept high→low)
        n = int(dur * SAMPLE_RATE)
        whoosh = []
        for i in range(n):
            rng = random.Random(i)
            freq = 2000 - 1600 * (i / n)     # sweep down
            whoosh.append(0.4 * math.sin(2 * math.pi * freq * i / SAMPLE_RATE)
                          + 0.25 * (rng.random() * 2 - 1))
        whoosh = adsr(whoosh, 0.005, 0.08, 0.1, 0.12)
        # Metallic ring
        ring = sine(1200, dur * 0.5, amp=0.3)
        ring = adsr(ring, 0.001, 0.03, 0.0, 0.15)
        ring = ring + [0.0] * (n - len(ring))
        return mix(whoosh, ring)

    write_wav(os.path.join(SFX_DIR, "player_attack.wav"), player_attack())

    # -- player_skill.wav : magical energy charge + release
    def player_skill():
        dur = 0.38
        n = int(dur * SAMPLE_RATE)
        # Ascending charge sweep
        charge = []
        for i in range(n):
            freq = 200 + 1800 * (i / n) ** 1.5
            charge.append(0.35 * math.sin(2 * math.pi * freq * i / SAMPLE_RATE))
        charge = adsr(charge, 0.01, 0.2, 0.4, 0.1)
        # Harmonic shimmer
        shimmer = mix(
            sine(440, dur, 0.2), sine(660, dur, 0.15),
            sine(880, dur, 0.1), sine(1100, dur, 0.07)
        )
        shimmer = adsr(shimmer, 0.02, 0.3, 0.2, 0.08)
        return mix(charge, shimmer)

    write_wav(os.path.join(SFX_DIR, "player_skill.wav"), player_skill())

    # -- player_heal.wav : warm, soothing chime arpeggio
    def player_heal():
        notes = ['C5','E5','G5','C6']
        parts = []
        offset = 0.0
        for n in notes:
            s = sine(note_freq(n), 0.4, amp=0.45)
            s = adsr(s, 0.01, 0.08, 0.5, 0.2)
            padded = silence(offset) + s
            parts.append(padded)
            offset += 0.1
        max_len = max(len(p) for p in parts)
        for i in range(len(parts)):
            parts[i] = parts[i] + [0.0] * (max_len - len(parts[i]))
        return fade(mix(*parts), 0.02, 0.25)

    write_wav(os.path.join(SFX_DIR, "player_heal.wav"), player_heal())

    # -- player_hit.wav : dull thud + pain grunt (low hit)
    def player_hit():
        dur = 0.25
        thud = mix(
            noise(dur, amp=0.55),
            sine(80, dur, amp=0.6),
            sine(120, dur, amp=0.4)
        )
        thud = adsr(thud, 0.001, 0.05, 0.1, 0.18)
        thud = lowpass(thud, 0.12)
        return fade(thud, 0.001, 0.05)

    write_wav(os.path.join(SFX_DIR, "player_hit.wav"), player_hit())

    # -- minion_attack.wav : elephant-like bellow + stomp
    def minion_attack():
        dur = 0.4
        n = int(dur * SAMPLE_RATE)
        # Deep bellow — descending pitch
        bellow = []
        for i in range(n):
            freq = 180 - 80 * (i / n)
            bellow.append(0.5 * math.sin(2 * math.pi * freq * i / SAMPLE_RATE)
                          + 0.2 * math.sin(2 * math.pi * freq * 2 * i / SAMPLE_RATE))
        bellow = adsr(bellow, 0.005, 0.15, 0.3, 0.2)
        # Stomp thud
        stomp = lowpass(mix(noise(0.15, 0.5), sine(60, 0.15, 0.7)), 0.1)
        stomp = adsr(stomp, 0.001, 0.08, 0.0, 0.06)
        stomp = stomp + silence(dur - 0.15)
        return mix(bellow, stomp)

    write_wav(os.path.join(SFX_DIR, "minion_attack.wav"), minion_attack())

    # -- boss_attack.wav : dramatic heavy impact with rumble
    def boss_attack():
        dur = 0.55
        n = int(dur * SAMPLE_RATE)
        # Heavy slam (low sub + mid punch)
        slam = []
        for i in range(n):
            freq = 120 - 90 * (i / n) ** 0.5
            slam.append(0.7 * math.sin(2 * math.pi * freq * i / SAMPLE_RATE))
        slam = adsr(slam, 0.001, 0.15, 0.1, 0.3)
        slam = lowpass(slam, 0.18)
        # Mid crack
        crack = mix(noise(0.12, 0.6), sine(300, 0.12, 0.4))
        crack = adsr(crack, 0.001, 0.06, 0.0, 0.06)
        crack = crack + silence(dur - 0.12)
        # Rumble tail
        rumble = noise(dur, amp=0.2)
        rumble = adsr(rumble, 0.05, 0.4, 0.1, 0.1)
        rumble = lowpass(rumble, 0.06)
        return mix(slam, crack, rumble)

    write_wav(os.path.join(SFX_DIR, "boss_attack.wav"), boss_attack())

    # -- hit.wav : clean enemy hit indicator (sharp punch + spark)
    def hit():
        dur = 0.18
        punch = mix(noise(dur, 0.5), sine(350, dur, 0.4), sine(500, dur, 0.25))
        punch = adsr(punch, 0.001, 0.04, 0.05, 0.12)
        return fade(punch, 0.001, 0.04)

    write_wav(os.path.join(SFX_DIR, "hit.wav"), hit())

    # -- pickup.wav : bright ascending chime (rewarding)
    def pickup():
        notes = ['G5','B5','D6']
        parts = []
        offset = 0.0
        for n in notes:
            s = sine(note_freq(n), 0.28, amp=0.5)
            s = adsr(s, 0.005, 0.04, 0.6, 0.12)
            padded = silence(offset) + s
            parts.append(padded)
            offset += 0.07
        max_len = max(len(p) for p in parts)
        for i in range(len(parts)):
            parts[i] = parts[i] + [0.0] * (max_len - len(parts[i]))
        return fade(mix(*parts), 0.002, 0.12)

    write_wav(os.path.join(SFX_DIR, "pickup.wav"), pickup())


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 55)
    print("  Angkor Mystery — Audio Generator")
    print("=" * 55)
    print("\n[BGM]")
    gen_menu_bgm()
    gen_jungle_bgm()
    gen_boss_bgm()
    gen_gameover_bgm()
    gen_victory_bgm()
    print("\n[SFX]")
    gen_sfx()
    print("\nDone! All audio files generated.")
    print(f"BGM -> {BGM_DIR}")
    print(f"SFX -> {SFX_DIR}")
