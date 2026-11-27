#!/usr/bin/env python3
"""Uebersetzt einen Musik-Clip (WAV von der Sound-KI) in Noten fuer den SID-Chip.

Ein WAV passt nicht in den C64 - 30 Sekunden waeren ueber 100 KB. Stattdessen
wird die Musik "abgehoert": Tempo erkennen, dann fuer jede Sechzehntelnote die
Melodie- und die Bassnote bestimmen. Heraus kommen Melodie, Bass und die passenden Akkorde;
der Player in game.asm macht daraus dreistimmige SID-Musik mit Schlagzeug.

Aufruf:  python3 transcribe.py [raw/NAME.wav]
Erzeugt: music.inc     (Noten + Frequenztabelle fuer acme)
         preview.wav   (so klingt die Uebersetzung ungefaehr - zum Vergleichen)
"""
import os
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.join(HERE, "raw", "theme_a.wav")

SR = 22050
FFT = 16384
LEAD_RANGE = (60, 96)         # MIDI-Noten: C4 bis C7
BASS_RANGE = (31, 57)         # G1 bis A3
LOWEST_NOTE = 24              # Notenwert 1 im C64 = MIDI 24 (C1)
NOTE_COUNT = 84
MAX_STEPS = 192               # 12 Takte
PAL_CLOCK = 985248
MAJOR = (0, 2, 4, 5, 7, 9, 11)
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "H"]


def load(path):
    rate, data = wavfile.read(path)
    data = data.astype(np.float64)
    if data.ndim > 1:
        data = data.mean(axis=1)
    data /= np.abs(data).max() or 1.0
    if rate != SR:
        g = np.gcd(rate, SR)
        data = resample_poly(data, SR // g, rate // g)
    return data


def onset_envelope(x, hop=256, size=1024):
    """Wie stark setzt an jeder Stelle etwas Neues ein (spektraler Fluss)."""
    window = np.hanning(size)
    frames = [np.abs(np.fft.rfft(x[i:i + size] * window)) for i in range(0, len(x) - size, hop)]
    mag = np.log1p(10 * np.array(frames))
    flux = np.maximum(0, np.diff(mag, axis=0)).sum(axis=1)
    return flux - flux.mean(), hop


def find_tempo(x):
    """Liefert (Dauer einer Sechzehntel in Samples, Startversatz in Samples, bpm)."""
    env, hop = onset_envelope(x)
    corr = np.correlate(env, env, mode="full")[len(env) - 1:]
    best, best_score = None, -1e18
    for bpm in np.arange(80, 170, 0.25):
        lag = 60.0 / bpm * SR / hop
        # Schlag, halber Schlag und zwei Schlaege sollen alle zur Musik passen
        score = sum(np.interp(lag * k, np.arange(len(corr)), corr) for k in (1, 2, 4)) + \
            0.5 * np.interp(lag / 2, np.arange(len(corr)), corr)
        if score > best_score:
            best, best_score = bpm, score
    sixteenth = 60.0 / best / 4 * SR
    step = sixteenth / hop
    offsets = np.linspace(0, step, 32, endpoint=False)
    scores = [np.interp(np.arange(off, len(env) - 1, step), np.arange(len(env)), env).sum() for off in offsets]
    return sixteenth, offsets[int(np.argmax(scores))] * hop, best


def midi_to_hz(m, tuning=0.0):
    return 440.0 * 2 ** ((m - 69 + tuning) / 12)


def analyse_steps(x, sixteenth, start):
    count = int((len(x) - start) / sixteenth) - 1
    size = int(sixteenth)
    window = np.hanning(size)
    spectra, loud = [], []
    for i in range(count):
        seg = x[int(start + i * sixteenth):][:size]
        loud.append(np.sqrt((seg ** 2).mean()))
        spectra.append(np.abs(np.fft.rfft(seg * window, FFT)))
    return np.array(spectra), np.array(loud)


def estimate_tuning(spectra):
    """Weicht die Stimmung der Aufnahme von 440 Hz ab? Ergebnis in Halbtoenen."""
    freqs = np.fft.rfftfreq(FFT, 1 / SR)
    band = (freqs > 200) & (freqs < 2000)
    deviations = []
    for mag in spectra:
        peak = np.argmax(np.where(band, mag, 0))
        if mag[peak] > 0:
            midi = 69 + 12 * np.log2(freqs[peak] / 440.0)
            deviations.append(midi - round(midi))
    return float(np.median(deviations)) if deviations else 0.0


def pick_notes(spectra, loud, note_range, tuning):
    """Pro Schritt die deutlichste Note im Bereich (0 = Pause) samt Deutlichkeit."""
    freqs = np.fft.rfftfreq(FFT, 1 / SR)
    candidates = list(range(note_range[0], note_range[1] + 1))
    notes, strength = [], []
    for mag in spectra:
        best, best_score = 0, 0.0
        for m in candidates:
            f = midi_to_hz(m, tuning)
            harmonics = [np.interp(f * h, freqs, mag) for h in range(1, 6)]
            if harmonics[0] < 0.3 * max(harmonics):     # Grundton muss selbst da sein
                continue
            score = sum(v * 0.75 ** h for h, v in enumerate(harmonics))
            if score > best_score:
                best, best_score = m, score
        notes.append(best)
        strength.append(best_score)
    strength = np.array(strength)
    floor = 0.12 * np.percentile(strength, 90)
    quiet = loud < 0.15 * np.median(loud)
    return [0 if (s < floor or q) else n for n, s, q in zip(notes, strength, quiet)]


def find_key(note_lists):
    histogram = np.zeros(12)
    for notes in note_lists:
        for n in notes:
            if n:
                histogram[n % 12] += 1
    scores = [sum(histogram[(root + s) % 12] for s in MAJOR) for root in range(12)]
    return int(np.argmax(scores))


def snap_to_key(notes, root):
    scale = {(root + s) % 12 for s in MAJOR}
    return [n if not n or n % 12 in scale else n - 1 for n in notes]


def smooth(notes):
    """Einzelne Ausreisser zwischen zwei gleichen Noten entfernen."""
    out = list(notes)
    for i in range(1, len(out) - 1):
        if out[i - 1] == out[i + 1] and out[i] != out[i - 1]:
            out[i] = out[i - 1]
    return out


def find_chords(bass, root):
    """Pro halbem Takt (8 Schritte) ein Dreiklang der Tonart ueber dem haeufigsten Basston."""
    scale = [(root + s) % 12 for s in MAJOR]
    chords, current = [], root
    for i in range(0, len(bass), 8):
        played = [n % 12 for n in bass[i:i + 8] if n]
        if played:
            current = max(set(played), key=played.count)
        degree = scale.index(current) if current in scale else 0
        base = 60 + current                       # Grundton in der Oktave ab C4
        third = base + (scale[(degree + 2) % 7] - current) % 12
        fifth = base + (scale[(degree + 4) % 7] - current) % 12
        chords.append((base, third, fifth))
    return chords


def encode(notes, loud):
    """Notenwerte fuer den C64: 0 Pause, 1-84 Note, +128 = Note weiterklingen lassen."""
    out = []
    for i, n in enumerate(notes):
        if not n:
            out.append(0)
            continue
        value = min(NOTE_COUNT, max(1, n - LOWEST_NOTE + 1))
        held = i > 0 and notes[i - 1] == n and loud[i] < 1.4 * loud[i - 1]
        out.append(value | 128 if held else value)
    return out


def render_preview(path, lead, bass, step_seconds):
    """Einfacher Synthesizer: Rechteck fuer die Melodie, Dreieck fuer den Bass."""
    n = int(step_seconds * SR)
    audio = np.zeros(n * len(lead))
    for voice, shape, volume in ((lead, "square", 0.22), (bass, "triangle", 0.4)):
        phase, age, freq = 0.0, 0, 0.0
        for i, value in enumerate(voice):
            if value == 0:
                continue
            if not value & 128:
                age = 0
            freq = midi_to_hz((value & 127) + LOWEST_NOTE - 1)
            t = np.arange(n)
            ph = (phase + freq * t / SR) % 1.0
            wave = np.where(ph < 0.5, 1.0, -1.0) if shape == "square" else 4 * np.abs(ph - 0.5) - 1
            envelope = 0.55 + 0.45 * np.exp(-(age + t) / (0.12 * SR))
            audio[i * n:(i + 1) * n] += wave * envelope * volume
            phase = (phase + freq * n / SR) % 1.0
            age += n
    wavfile.write(path, SR, (audio * 32000).astype(np.int16))


def main():
    source = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    x = load(source)
    sixteenth, start, bpm = find_tempo(x)
    spectra, loud = analyse_steps(x, sixteenth, start)
    tuning = estimate_tuning(spectra)
    lead = smooth(pick_notes(spectra, loud, LEAD_RANGE, tuning))
    bass = smooth(pick_notes(spectra, loud, BASS_RANGE, tuning))
    root = find_key([lead, bass])
    lead, bass = snap_to_key(lead, root), snap_to_key(bass, root)

    # Die meisten Notenwechsel sollen auf geraden Schritten liegen (Achtelraster)
    changes = [i for i in range(1, len(lead)) if lead[i] != lead[i - 1]]
    if sum(i % 2 for i in changes) > len(changes) / 2:
        lead, bass, loud = lead[1:], bass[1:], loud[1:]

    steps = min(MAX_STEPS, len(lead) // 16 * 16)
    lead, bass, loud = lead[:steps], bass[:steps], loud[:steps]
    step_frames = int(min(9, max(4, round(sixteenth / SR * 50))))
    lead_data, bass_data = encode(lead, loud), encode(bass, loud)
    chords = find_chords(bass, root)

    with open(os.path.join(HERE, "music.inc"), "w") as f:
        f.write(f"; erzeugt von transcribe.py aus {os.path.basename(source)} - nicht von Hand aendern\n")
        f.write("; Notenwert: 0 = Pause, 1-84 = Note (1 = C1), +128 = weiterklingen lassen\n")
        f.write(f"MUSIC_STEPS = {steps}\nMUSIC_STEP_FRAMES = {step_frames}\n")
        for name, data in (("music_lead", lead_data), ("music_bass", bass_data)):
            f.write(name + "\n")
            for i in range(0, steps, 16):
                f.write("    !byte " + ", ".join(str(v) for v in data[i:i + 16]) + "\n")
        f.write("; Akkorde (Dreiklang) pro halbem Takt, fuer das Arpeggio\n")
        for i, name in enumerate(("music_chord_a", "music_chord_b", "music_chord_c")):
            f.write(name + "\n    !byte " + ", ".join(str(c[i] - LOWEST_NOTE + 1) for c in chords) + "\n")
        freq = [min(65535, round(midi_to_hz(LOWEST_NOTE + i) * 2 ** 24 / PAL_CLOCK)) for i in range(NOTE_COUNT)]
        f.write("; SID-Frequenzen (PAL), Index = Notenwert - 1\n")
        f.write("freq_lo\n    !byte " + ", ".join(str(v & 255) for v in freq) + "\n")
        f.write("freq_hi\n    !byte " + ", ".join(str(v >> 8) for v in freq) + "\n")
    render_preview(os.path.join(HERE, "preview.wav"), lead_data, bass_data, step_frames / 50)

    def stats(notes):
        played = [n for n in notes if n]
        changes = sum(1 for a, b in zip(notes, notes[1:]) if a != b)
        return (f"{len(played) * 100 // len(notes)} % klingend, {changes} Wechsel, "
                f"Umfang {min(played) if played else 0}-{max(played) if played else 0}")

    print(f"{os.path.basename(source)}: {bpm:.1f} bpm, Tonart {NAMES[root]}-Dur, "
          f"Stimmung {tuning * 100:+.0f} Cent, {steps} Schritte zu {step_frames} Bildern "
          f"({steps * step_frames / 50:.1f} s)")
    print("  Melodie:", stats(lead))
    print("  Bass:   ", stats(bass))
    print("  Melodie Takt 1-2:", " ".join(NAMES[n % 12] + str(n // 12 - 1) if n else "--" for n in lead[:32]))
    print("  Bass    Takt 1-2:", " ".join(NAMES[n % 12] + str(n // 12 - 1) if n else "--" for n in bass[:32]))


if __name__ == "__main__":
    main()
