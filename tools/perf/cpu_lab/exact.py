#!/usr/bin/env python3
"""exact.py A.json B.json [SONG..] [--when]: do two builds sound the same on the FM-1, sample by sample?

A and B are `verify_hw.py save` results made with SPOOL_REC_EXACT=1 in the environment (without it sox adds dither, and
every channel differs by 1). For each song the two recordings are laid over each other, then for each USB channel (ch0,
ch1 the mix, ch2.. tracks 1..) it prints how many samples are equal, the largest and the rms difference in 16-bit steps,
and the share that differs in each twentieth of the song.

Only a track that repeats can be judged: random parts, free LFOs and drift make a track differ between two runs of ONE
build, and the mix with it. So make two recordings of main and compare those first. A track that is the same there to
1-3 steps (a tap's rounding, the order in which the two cores add voices) must be the same here.
Nothing makes the others repeat: sending the FM-1 nothing while a song plays was tried (1 January 2027), and main differed
from itself as before. Compare shares instead: a new difference shows as more than main has with itself.

--when: in place of that, the stretches where a track differs by more than 3 steps, in seconds from the song's first sound,
each with its largest difference. A track that repeats but for one bar shows it there, and a new difference stands out."""
import json
import sys
import wave

import numpy as np

RATE = 44100


def read(path):
    with wave.open(path) as w:
        n = w.getnchannels()
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32)
    return x[:len(x) // n * n].reshape(-1, n)


def overlay(x, y, lag):
    a, b = max(0, -lag), max(0, lag)
    m = min(len(x) - a, len(y) - b)
    return x[a:a + m], y[b:b + m]


def find_lag(x, y):
    """how many samples y is behind x: 3 seconds of each track from second 4 on, at most a second either way (a song's
    bars look alike: further away another bar may fit better), the track that then has the most equal samples decides"""
    at, n, best = 4 * RATE, 1 << 17, (-1.0, 0)
    for ch in range(2, x.shape[1]):
        s = x[at:at + n, ch]
        if len(s) < n or np.abs(s).max() < 50:
            continue
        size = 1 << 21
        c = np.fft.irfft(np.fft.rfft(y[:, ch], size) * np.conj(np.fft.rfft(s, size)))
        lag = int(np.argmax(c[at - RATE:at + RATE])) - RATE
        p, q = overlay(x[:, ch], y[:, ch], lag)
        best = max(best, (float(np.mean(p == q)), lag))
    return best[1]


def when(x, y, more_than=3, apart=RATE // 4):
    """the stretches where the tracks differ by more than `more_than` steps; those under `apart` samples from each other are one"""
    heard = np.nonzero(np.abs(x[:, 2:]).max(axis=1) > 20)[0]
    zero = heard[0] if len(heard) else 0
    for ch in range(2, x.shape[1]):
        d = np.abs(x[:, ch] - y[:, ch])
        at = np.nonzero(d > more_than)[0]
        if not len(at):
            continue
        cut = np.nonzero(np.diff(at) > apart)[0]
        runs = list(zip(np.r_[at[0], at[cut + 1]], np.r_[at[cut], at[-1]]))
        print(f"  T{ch - 1}: " + ", ".join(f"{(s - zero) / RATE:.2f}-{(e - zero) / RATE:.2f} s ({d[s:e + 1].max():.0f})" for s, e in runs[:12])
              + (f" and {len(runs) - 12} more" if len(runs) > 12 else ""))


def main():
    args = [x for x in sys.argv[1:] if x != "--when"]
    if len(args) < 2:
        sys.exit(__doc__)
    a, b = (json.load(open(p))["songs"] for p in args[:2])
    for song in args[2:] or [s for s in a if s in b]:
        x, y = read(a[song]["audio"]["wav"]), read(b[song]["audio"]["wav"])
        lag = find_lag(x, y)
        print(f"{song}: B is {lag} samples behind A")
        x, y = overlay(x, y, lag)
        if "--when" in sys.argv:
            when(x, y)
            continue
        for ch in range(x.shape[1]):
            if np.abs(x[:, ch]).max() < 2 and np.abs(y[:, ch]).max() < 2:
                continue
            d = np.abs(x[:, ch] - y[:, ch])
            where = " ".join(f"{np.mean(k > 0) * 100:.0f}" for k in np.array_split(d, 20))
            print(f"  ch{ch}: same {np.mean(d == 0) * 100:6.2f}%  max {d.max():5.0f}  rms {np.sqrt(np.mean(d * d)):8.2f} | {where}")


if __name__ == "__main__":
    main()
