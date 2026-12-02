"""Sound for animations, synthesized (no audio files needed). Pure numpy + wave.

    from sound import engine_sound, rpm_curve, write_wav, mux_audio
    rpm = rpm_curve(duration, [(0, 10500), (1.6, 12000), (1.65, 10300), (3.4, 12000)])
    write_wav("engine.wav", engine_sound(rpm, cylinders=6))
    mux_audio("anim.mp4", "engine.wav", "anim_sound.mp4")

engine_sound builds the note from the firing frequency (rpm / 60 * cylinders / 2 for a
four-stroke): harmonics with falling amplitude, a soft-clipped (raspy) mix, combustion noise
that pulses at the firing rate, an optional turbo whistle and wind/road noise. Use
`rpm_curve` with sharp drops for gear shifts. Works for cars, bikes, boats, drones (set
cylinders and rpm range to the machine).
"""
import math
import subprocess
import wave

import numpy as np

RATE = 44100


def rpm_curve(duration, points, rate=RATE):
    """Piecewise-linear rpm over time: points = [(t_seconds, rpm), ...]."""
    t = np.arange(int(duration * rate)) / rate
    ts, vs = zip(*points)
    return np.interp(t, ts, vs)


def _lowpass(x, cutoff, rate=RATE):
    a = math.exp(-2 * math.pi * cutoff / rate)
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):          # one-pole filter; fine for a few seconds of audio
        acc = (1 - a) * v + a * acc
        y[i] = acc
    return y


def engine_sound(rpm, cylinders=6, harmonics=10, rasp=2.5, noise=0.25, turbo=0.04,
                 wind=0.12, seed=0, rate=RATE):
    """Mono engine sound in -1..1 for an rpm array (one value per sample)."""
    rng = np.random.default_rng(seed)
    fire = rpm / 60.0 * cylinders / 2.0                   # firing frequency, Hz
    phase = 2 * np.pi * np.cumsum(fire) / rate
    tone = np.zeros_like(rpm, dtype=np.float64)
    for k in range(1, harmonics + 1):
        jitter = 1 + 0.002 * rng.standard_normal()       # slightly detuned partials
        tone += np.sin(k * phase * jitter + rng.uniform(0, 6.28)) / k ** 0.9
    half = 0.35 * np.sin(0.5 * phase)                     # sub-harmonic: the "grumble"
    x = tone / harmonics * 3 + half
    x = np.tanh(rasp * x)                                 # soft clipping = rasp
    pulse = 0.5 + 0.5 * np.sin(phase)                     # combustion noise at firing rate
    x += noise * rng.standard_normal(len(x)) * pulse ** 2
    if turbo:
        x += turbo * np.sin(2 * np.pi * np.cumsum(rpm * 1.9) / rate)
    if wind:
        w = rng.standard_normal(len(x))
        x += wind * (w - _lowpass(w, 2500, rate)) * 0.6 + wind * _lowpass(w, 300, rate) * 3
    fade = np.minimum(1, np.arange(len(x)) / (0.05 * rate))
    x *= fade * fade[::-1]
    return x / (np.max(np.abs(x)) + 1e-9) * 0.9


def write_wav(path, mono, pan=None, rate=RATE):
    """16-bit stereo WAV. pan: None (centre) or an array -1 (left) .. 1 (right)."""
    if pan is None:
        pan = np.zeros_like(mono)
    left = mono * np.sqrt((1 - pan) / 2)
    right = mono * np.sqrt((1 + pan) / 2)
    data = (np.stack([left, right], 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(data.tobytes())
    return path


def mux_audio(video, audio, out):
    """Copy the video stream and add the audio (AAC), cut to the shorter of the two."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", audio,
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True)
    print("MUXED", out)
    return out
