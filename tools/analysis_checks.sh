#!/usr/bin/env bash
# Supplementary analysis used in the report (optional; needs python3 and a build).
#
#   tools/analysis_checks.sh <bin_dir> > results/logs/analysis_checks.txt
#
# 1. Replays each index's --dump stream through `sim` and checks that the buffer
#    line equals the one index_sim printed (the index really uses the same pool).
# 2. Measures, at every full-pool miss under LRU-2, how many resident pages have
#    only one recorded access (the "probation" population the report discusses).
set -euo pipefail
B="${1:?usage: tools/analysis_checks.sh <bin_dir>}"
cd "$(dirname "$0")/.."
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "# 1. index_sim buffer line vs sim on the same page-access stream"
for job in "idx_point.ops hash" "idx_point.ops btree" "idx_range.ops btree"; do
  set -- $job
  "$B/index_sim" "traces/$1" "$2" 32 lru --dump | head -n -2 > "$TMP/$2_$1.trace"
  for f in 32 128; do
    for p in lru clock lru2 arc; do
      a=$("$B/index_sim" "traces/$1" "$2" "$f" "$p" | tail -1)
      b=$("$B/sim" "$TMP/$2_$1.trace" "$f" "$p")
      if [[ "$a" == "$b" ]]; then echo "MATCH $1 $2 $a"; else echo "DIFF  $1 $2 $a vs $b"; fi
    done
  done
done

echo
echo "# 2. LRU-2: once-referenced resident pages at each full-pool miss"
python3 -I - "$TMP/btree_idx_point.ops.trace" "$TMP/hash_idx_point.ops.trace" \
  "$TMP/btree_idx_range.ops.trace" traces/zipf_reads.trace traces/mixed.trace <<'EOF'
import os, sys
sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import ref_model as R
for path in sys.argv[1:]:
    for frames in (32, 128):
        trace = R.read_trace(path)
        pol, resident, counts = R.LRU2(frames), set(), []
        for page, _ in trace:
            full = page not in resident and len(resident) >= frames
            if full:
                counts.append(sum(1 for h in pol.hist.values() if len(h) < 2))
            victim = pol.access(page, resident, full)
            if victim is not None:
                resident.discard(victim)
            resident.add(page)
        counts.sort()
        share = sum(1 for c in counts if c <= 1) / len(counts)
        print("%-26s frames=%-3d full-pool misses=%-6d median once-referenced residents=%d"
              "  share of misses with <=1: %.3f"
              % (os.path.basename(path), frames, len(counts), counts[len(counts) // 2], share))
EOF
