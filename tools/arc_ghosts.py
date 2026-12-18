#!/usr/bin/env python3
"""ARC ghost-list activity on a page-access stream, using the reference model
in tools/ref_model.py (whose totals equal the C++ output on every run).

The input is a trace file or an `index_sim --dump` stream (same "<page> <R|W>"
format; the two trailing CSV lines of a dump are ignored). Prints, per frame
count: B1 and B2 ghost hits, how often p rose or fell, the mean and final p,
and the totals line.

    python3 tools/arc_ghosts.py <name> <trace_or_dump> [frames ...]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ref_model  # noqa: E402


def read_stream(path):
    out = []
    for line in open(path):
        parts = line.split()
        if len(parts) == 2 and parts[1] in ("R", "W") and parts[0].isdigit():
            out.append((int(parts[0]), parts[1] == "W"))
    return out


def main(argv):
    name, path = argv[1], argv[2]
    frames_list = [int(x) for x in argv[3:]] or [32, 128]
    trace = read_stream(path)
    for frames in frames_list:
        st = {"b1": 0, "b2": 0, "psum": 0.0}

        def on_step(i, page, w, hit, victim, vd, pol, dirty):
            if pol.note.startswith("case III:"):
                st["b2"] += 1
            elif pol.note.startswith("case II:"):
                st["b1"] += 1
            st["psum"] += pol.p
            st["pol"] = pol

        line = ref_model.simulate(trace, frames, "arc", on_step)
        pol = st["pol"]
        print("%s frames=%d accesses=%d b1_ghost_hits=%d b2_ghost_hits=%d mean_p=%.1f final_p=%.1f "
              "final_T1=%d final_T2=%d total=%s"
              % (name, frames, len(trace), st["b1"], st["b2"], st["psum"] / len(trace), pol.p,
                 len(pol.T1), len(pol.T2), line))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
