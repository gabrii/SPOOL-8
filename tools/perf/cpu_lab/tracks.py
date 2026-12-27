"""tracks.py REC.wav...: the level of each channel (dB, the whole recording) of verify_hw.py's USB recordings: the master's two,
then the eight tracks. Two builds that play the same differ by tenths; a track that lost notes shows here. Needs sox, numpy"""
import subprocess
import sys

import numpy as np
for p in sys.argv[1:]:
    n, fs = (int(subprocess.check_output(["soxi", k, p])) for k in ("-c", "-r"))
    x = np.frombuffer(subprocess.check_output(["sox", p, "-t", "raw", "-e", "signed", "-b", "32", "-"]), "<i4").reshape(-1, n) / 2 ** 31
    print(p, f"{len(x) / fs:.1f} s", " ".join(f"{20 * np.log10(np.sqrt((x[:, i] ** 2).mean()) + 1e-9):6.1f}" for i in range(n)))
