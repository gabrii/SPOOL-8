#!/usr/bin/env python3
"""play_tours.py TREE TOURS OUT: play the tours (tours.py wrote them to TOURS) and TREE's own test scenarios (their sound recorded
from the first line on) with TREE's app/build/host/loom_host; OUT gets a line each: name, sha256 of its sound (or silent, failed).
Two trees sound the same where their two files are the same. Three processes, about half a minute.

The simulator reads the real clock here and there: build both trees from copies whose clock_gettime(CLOCK_MONOTONIC, &t) in
base/host/plat_host.c and app/host.c is a constant. The scenarios that load a sample bank need TREE/build/gen (made by
tests/run_tests.sh); without it they fail alike on both trees and say nothing."""
import concurrent.futures as cf, hashlib, subprocess, sys, tempfile
from pathlib import Path


def play(tree: Path, xy: Path, tour: bool) -> str:
    text = xy.read_text()
    if not tour and "\nwav " not in text:
        text = "wav all.wav\n" + text + "\nwavstop\n"
    with tempfile.TemporaryDirectory(prefix="play_tours_") as td:
        script = Path(td) / "s.xy"
        script.write_text(text)
        try:
            r = subprocess.run([str(tree / "app/build/host/loom_host"), str(script), td], capture_output=True, cwd=tree, timeout=300)
        except subprocess.TimeoutExpired:
            return f"{xy.stem} timeout"
        h, sound = hashlib.sha256(), False
        for w in sorted(Path(td).glob("*.wav")):
            b = w.read_bytes()
            h.update(b)
            sound |= any(b[44:])
    return f"{xy.stem} {'failed' if r.returncode else h.hexdigest() if sound else 'silent'}"


def main() -> None:
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    tree, tours = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    jobs = [(tree, p, True) for p in sorted(tours.glob("tour_*.xy"))]
    jobs += [(tree, p, False) for p in sorted((tree / "tests/scenarios").glob("*.xy"))]
    with cf.ThreadPoolExecutor(3) as ex:
        lines = list(ex.map(lambda j: play(*j), jobs))
    Path(sys.argv[3]).write_text("\n".join(lines) + "\n")
    n = {k: sum(x.endswith(k) for x in lines) for k in ("silent", "failed", "timeout")}
    print(f"{len(lines)} played, {len(lines) - sum(n.values())} with sound; {n}")


if __name__ == "__main__":
    main()
