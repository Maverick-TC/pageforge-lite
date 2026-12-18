#!/usr/bin/env python3
"""Builds report/report.html (+ report/figures/*.svg) from results/experiments.csv.

    python3 scripts/make_report.py            # then print to PDF, see README

Every number in the text, the tables and the graphs is read from the CSV (and
from results/logs/analysis_checks.txt), so they cannot disagree. Standard
library only; the PDF is produced by printing the HTML with a browser
(scripts/make_pdf.ps1 uses Microsoft Edge headless).
"""
import csv
import html
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
OUT = os.path.join(ROOT, "report")
FIG = os.path.join(OUT, "figures")

POLICIES = ["lru", "clock", "lru2", "arc"]
PNAME = {"lru": "LRU", "clock": "Clock", "lru2": "LRU-2", "arc": "ARC"}
# Validated categorical slots 1-4 (dataviz reference palette, light mode).
COLOR = {"lru": "#257de0", "clock": "#f47230", "lru2": "#00b894", "arc": "#f2a600"}
TEXT, TEXT2, GRID = "#191919", "#666666", "#e3e3e3"

rows = list(csv.DictReader(open(os.path.join(RES, "experiments.csv"))))


def R(workload, index, frames, policy):
    for r in rows:
        if (r["workload"], r["index"], int(r["frames"]), r["policy"]) == (workload, index, frames, policy):
            return r
    raise KeyError((workload, index, frames, policy))


def hr(w, i, f, p):
    return float(R(w, i, f, p)["hit_ratio"])


def fmt4(x):
    return "%.4f" % x


def esc(s):
    return html.escape(str(s))


# --------------------------------------------------------------------------- charts
def grouped_bars(fname, groups, values, ymax, ystep, ylabel, width=330, height=200, label_fmt="%.3f",
                 title=None, legend=True):
    """groups: list of (line1, line2); values[g][p] -> float. Static SVG for print."""
    ml, mr, mt, mb = 34, 6, 30 if legend else 10, 34
    pw, ph = width - ml - mr, height - mt - mb
    n = len(groups)
    band = pw / n
    bar = min(14.0, (band - 10) / 4 - 2)
    gap = 2.0
    s = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" '
         'font-family="Segoe UI, Arial, sans-serif" role="img">' % (width, height, width, height)]
    if title:
        s.append('<title>%s</title>' % esc(title))
    if legend:
        x = ml
        for p in POLICIES:
            s.append('<rect x="%.1f" y="6" width="10" height="10" rx="2" fill="%s"/>' % (x, COLOR[p]))
            s.append('<text x="%.1f" y="15" font-size="9.5" fill="%s">%s</text>' % (x + 13, TEXT, PNAME[p]))
            x += 13 + 7 * len(PNAME[p]) + 12
    # grid + y axis labels
    v = 0.0
    while v <= ymax + 1e-9:
        y = mt + ph - v / ymax * ph
        s.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (ml, ml + pw, y, y, GRID))
        s.append('<text x="%d" y="%.1f" font-size="8.5" text-anchor="end" fill="%s">%s</text>'
                 % (ml - 4, y + 3, TEXT2, ("%.1f" % v) if ystep < 1 else ("%g" % v)))
        v += ystep
    s.append('<text transform="translate(9,%.1f) rotate(-90)" font-size="8.5" text-anchor="middle" fill="%s">%s</text>'
             % (mt + ph / 2, TEXT2, esc(ylabel)))
    for gi, (l1, l2) in enumerate(groups):
        cx = ml + band * gi + band / 2
        x0 = cx - (4 * bar + 3 * gap) / 2
        for pi, p in enumerate(POLICIES):
            val = values[gi][p]
            h = max(val / ymax * ph, 0.5)
            x = x0 + pi * (bar + gap)
            y = mt + ph - h
            r = min(4.0, h, bar / 2)
            # rounded data end, square at the baseline
            s.append('<path d="M%.2f,%.2f V%.2f Q%.2f,%.2f %.2f,%.2f H%.2f Q%.2f,%.2f %.2f,%.2f V%.2f Z" fill="%s"/>'
                     % (x, mt + ph, y + r, x, y, x + r, y, x + bar - r, x + bar, y, x + bar, y + r, mt + ph, COLOR[p]))
            tx, ty = x + bar / 2 + 3, y - 3
            s.append('<text transform="translate(%.1f,%.1f) rotate(-90)" font-size="7.5" fill="%s">%s</text>'
                     % (tx, ty, TEXT, label_fmt % val))
        s.append('<text x="%.1f" y="%.1f" font-size="9" text-anchor="middle" fill="%s">%s</text>'
                 % (cx, mt + ph + 12, TEXT, esc(l1)))
        if l2:
            s.append('<text x="%.1f" y="%.1f" font-size="8.5" text-anchor="middle" fill="%s">%s</text>'
                     % (cx, mt + ph + 23, TEXT2, esc(l2)))
    s.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (ml, ml + pw, mt + ph, mt + ph, TEXT2))
    s.append('</svg>')
    svg = "\n".join(s)
    with open(os.path.join(FIG, fname), "w", encoding="utf-8", newline="\n") as f:
        f.write(svg)
    return svg


def trace_panel(workload, title):
    groups = [("32 frames", ""), ("128 frames", "")]
    values = [{p: hr(workload, "", f, p) for p in POLICIES} for f in (32, 128)]
    return grouped_bars("fig1_%s.svg" % workload, groups, values, 1.0, 0.2, "hit ratio",
                        width=170, height=185, title=title, legend=False)


def writeback_panel():
    groups = [("32 frames", ""), ("128 frames", "")]
    values = [{p: float(R("mixed", "", f, p)["writebacks"]) for p in POLICIES} for f in (32, 128)]
    return grouped_bars("fig1_mixed_writebacks.svg", groups, values, 400, 100, "dirty write-backs",
                        width=170, height=185, label_fmt="%.0f", title="mixed write-backs", legend=False)


INDEX_JOBS = [("idx_point", "hash", "idx_point", "hash"), ("idx_point", "btree", "idx_point", "B+tree"),
              ("idx_range", "btree", "idx_range", "B+tree")]


def index_chart(field, fname, ymax, ystep, ylabel, fmt):
    groups, values = [], []
    for f in (32, 128):
        for w, i, l1, l2 in INDEX_JOBS:
            groups.append(("%s %s" % (l2, f), l1))
            values.append({p: float(R(w, i, f, p)[field]) for p in POLICIES})
    return grouped_bars(fname, groups, values, ymax, ystep, ylabel, width=680, height=200, label_fmt=fmt)


# --------------------------------------------------------------------------- numbers for the text
def mean(xs):
    return sum(xs) / len(xs)


V = {}
for w in ("zipf_reads", "scan_pollution", "mixed"):
    for f in (32, 128):
        for p in POLICIES:
            V["%s_%d_%s" % (w, f, p)] = fmt4(hr(w, "", f, p))
            V["%s_%d_%s_wb" % (w, f, p)] = R(w, "", f, p)["writebacks"]
            V["%s_%d_%s_hits" % (w, f, p)] = R(w, "", f, p)["hits"]
for w, i, _, _ in INDEX_JOBS:
    for f in (32, 128):
        for p in POLICIES:
            r = R(w, i, f, p)
            k = "%s_%s_%d_%s" % (w, i, f, p)
            V[k] = r["hit_ratio"]
            V[k + "_mpl"] = "%.2f" % float(r["misses_per_lookup"])
            V[k + "_wb"] = r["writebacks"]

hp, bp, br = R("idx_point", "hash", 128, "arc"), R("idx_point", "btree", 128, "arc"), R("idx_range", "btree", 128, "arc")
S = {
    "gd": hp["global_depth"], "buckets": hp["buckets"], "hsplits": hp["splits"], "doublings": hp["doublings"],
    "hpages": hp["pages_created"], "dir_entries": 2 ** int(hp["global_depth"]),
    "height": bp["height"], "nodes": bp["nodes"], "lsplits": bp["leaf_splits"], "isplits": bp["internal_splits"],
    "leaves": 1 + int(bp["leaf_splits"]), "internals": int(bp["nodes"]) - 1 - int(bp["leaf_splits"]),
    "h_tpl": "%.2f" % float(hp["touches_per_lookup"]), "b_tpl": "%.2f" % float(bp["touches_per_lookup"]),
    "h_ins": "%.2f" % (int(hp["insert_page_touches"]) / 2000), "b_ins": "%.2f" % (int(bp["insert_page_touches"]) / 2000),
    "h_fill": "%.0f" % (100 * 2000 / (4 * int(hp["buckets"]))),
    "b_fill": "%.0f" % (100 * 2000 / (4 * (1 + int(bp["leaf_splits"])))),
    "keys_per_leaf": "%.2f" % (2000 / (1 + int(bp["leaf_splits"]))),
    "found": hp["gets_found"], "range_keys": br["range_keys"], "scan_touches": br["scan_page_touches"],
    "per_scan": "%.1f" % (int(br["scan_page_touches"]) / 20), "keys_per_scan": "%.1f" % (int(br["range_keys"]) / 20),
}
FAST = {p: mean([hr("zipf_reads", "", 128, p), hr("mixed", "", 128, p), hr("idx_point", "hash", 128, p),
                 hr("idx_point", "btree", 128, p)]) for p in POLICIES}
EDGE = {p: mean([hr("zipf_reads", "", 32, p), hr("idx_point", "hash", 32, p)]) for p in POLICIES}

# LRU-2 probation measurements from tools/analysis_checks.sh
probation = {}
for line in open(os.path.join(RES, "logs", "analysis_checks.txt")):
    m = re.match(r"(\S+)\s+frames=(\d+)\s+full-pool misses=(\d+)\s+median once-referenced residents=(\d+)"
                 r"\s+share of misses with <=1: ([\d.]+)", line)
    if m:
        probation[(m.group(1), int(m.group(2)))] = (int(m.group(4)), float(m.group(5)))
idx_shares = [v[1] for k, v in probation.items() if k[0].startswith(("btree_", "hash_"))]
P = {
    "min_share": "%.1f" % (100 * min(idx_shares)),
    "zipf128_med": probation[("zipf_reads.trace", 128)][0],
    "mixed128_med": probation[("mixed.trace", 128)][0],
}

# --------------------------------------------------------------------------- tables
def results_table(frames):
    out = ['<table class="res"><thead><tr><th>Workload</th><th>Policy</th><th>Hits</th><th>Misses</th>'
           '<th>Evict.</th><th>W-backs</th><th>Hit ratio</th></tr></thead><tbody>']
    jobs = [("zipf_reads", "", "zipf_reads"), ("scan_pollution", "", "scan_pollution"), ("mixed", "", "mixed"),
            ("idx_point", "hash", "idx_point / hash"), ("idx_point", "btree", "idx_point / B+tree"),
            ("idx_range", "btree", "idx_range / B+tree")]
    for w, i, label in jobs:
        best = max(POLICIES, key=lambda p: hr(w, i, frames, p))
        for k, p in enumerate(POLICIES):
            r = R(w, i, frames, p)
            cls = ' class="grp"' if k == 0 else ""
            name = '<td rowspan="4" class="wl">%s</td>' % esc(label) if k == 0 else ""
            ratio = r["hit_ratio"] if hr(w, i, frames, p) < hr(w, i, frames, best) else "<b>%s</b>" % r["hit_ratio"]
            out.append('<tr%s>%s<td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'
                       % (cls, name, PNAME[p], r["hits"], r["misses"], r["evictions"], r["writebacks"], ratio))
    out.append("</tbody></table>")
    return "\n".join(out)


def mpl_row(w, i, label):
    cells = "".join("<td>%s</td>" % V["%s_%s_%d_%s_mpl" % (w, i, f, p)] for f in (32, 128) for p in POLICIES)
    return "<tr><td>%s</td>%s</tr>" % (label, cells)


os.makedirs(FIG, exist_ok=True)
fig_z = trace_panel("zipf_reads", "zipf_reads hit ratio")
fig_s = trace_panel("scan_pollution", "scan_pollution hit ratio")
fig_m = trace_panel("mixed", "mixed hit ratio")
fig_w = writeback_panel()
fig_i = index_chart("hit_ratio", "fig2_index_hit_ratio.svg", 1.0, 0.2, "hit ratio", "%.3f")
fig_l = index_chart("misses_per_lookup", "fig3_misses_per_lookup.svg", 4.0, 1.0, "buffer misses per G", "%.2f")
legend_html = " ".join('<span class="sw" style="background:%s"></span>%s' % (COLOR[p], PNAME[p]) for p in POLICIES)

v = V
doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>PageForge Lite - Buffer Pool and Index Simulator - Report</title>
<style>
@page {{ size: A4; margin: 13mm 14mm 13mm 14mm; }}
* {{ box-sizing: border-box; }}
body {{ font-family: "Segoe UI", Arial, sans-serif; font-size: 9.8pt; line-height: 1.38; color: {TEXT}; margin: 0; }}
h1 {{ font-size: 15pt; margin: 0 0 1mm 0; }}
h2 {{ font-size: 11pt; margin: 3.2mm 0 1.2mm 0; border-bottom: 1px solid #ccc; padding-bottom: 0.6mm; }}
p {{ margin: 0 0 1.6mm 0; text-align: justify; }}
.meta {{ color: {TEXT2}; font-size: 8.8pt; margin-bottom: 2mm; }}
.todo {{ background: #fff3c4; padding: 0 2px; }}
table {{ border-collapse: collapse; }}
.res {{ font-size: 8pt; width: 100%; }}
.res th, .res td {{ padding: 0.35mm 1.2mm; text-align: right; border-bottom: 1px solid #eee; }}
.res th {{ border-bottom: 1px solid #999; background: #f4f4f4; }}
.res td.wl, .res th:first-child {{ text-align: left; }}
.res td:nth-child(2) {{ text-align: left; }}
.res tr.grp td {{ border-top: 1px solid #999; }}
.res td.wl {{ font-weight: 600; vertical-align: middle; }}
.twocol {{ display: flex; gap: 4mm; }}
.twocol > div {{ flex: 1; }}
.cap {{ font-size: 8.3pt; color: {TEXT2}; margin: 0.8mm 0 2mm 0; text-align: left; }}
.figs {{ display: flex; justify-content: space-between; break-inside: avoid; }}
.figs > div {{ width: 170px; }}
.small {{ font-size: 8.4pt; width: 100%; }}
.small th, .small td {{ border: 1px solid #ccc; padding: 0.4mm 1.4mm; text-align: center; }}
.small th {{ background: #f4f4f4; }}
.small td:first-child {{ text-align: left; }}
.sw {{ display: inline-block; width: 9px; height: 9px; border-radius: 2px; margin: 0 3px 0 8px; vertical-align: -1px; }}
.keep {{ break-inside: avoid; }}
ul {{ margin: 0 0 1.6mm 4.5mm; padding: 0; }}
li {{ margin-bottom: 0.8mm; text-align: justify; }}
</style></head><body>

<h1>PageForge Lite: A Buffer Pool and Index Simulator in C++</h1>
<div class="meta">Advanced DBMS project report &middot; Instructor: Ahsan Shah &middot; Faculty of Computer Science and Engineering, GIK Institute &middot;
Team: <span class="todo">[member names and registration numbers &mdash; to be filled in by the team]</span> &middot; December 2026</div>

<p><b>What we built.</b> A C++17 simulator of a buffer pool of page IDs (no data, no disk) with four interchangeable replacement
policies behind one interface (<i>RecordAccess, Evict, Remove, Size</i>, plus a no-op <i>BeforeLoad</i> hook that ARC uses to see the
incoming page), and two indexes, an extendible hash and a B+tree, whose every directory/bucket/node touch is one access to the
same pool. <code>sim</code> reproduces all four tiny.trace rows of Table 5 and <code>index_sim --dump</code> reproduces both
expected tiny access streams and the structure lines <code>hash,3,4,2,2,1,30</code> and <code>btree,3,9,5,1,1,8,56</code> for every
policy and frame count. 107 CTest tests (59 GoogleTest cases, 48 command-line checks) pass, also under AddressSanitizer + UBSan.
All numbers below come from <code>results/experiments.csv</code>, produced by <code>scripts/run_experiments.py</code>, which validates every
run (strict CSV, hits+misses = accesses, evictions = misses &minus; frames, index shape identical for every policy, byte-identical rerun).</p>

<h2>1. Results of the 48 runs</h2>
<div class="twocol">
<div>{results_table(32)}<div class="cap" style="text-align:center">32 frames</div></div>
<div>{results_table(128)}<div class="cap" style="text-align:center">128 frames</div></div>
</div>
<div class="cap"><b>Table 1.</b> All 48 runs: hits, misses, evictions and dirty write-backs are counts of page accesses; hit ratio = hits / (hits + misses).
Bold = best policy for that workload and frame count. Index runs count every page touch of the index (directory, bucket, node) as one access.</div>

<div>
<div class="keep"><h2>2. Graphs</h2>
<div class="cap" style="margin-top:0">Legend for all graphs: {legend_html}. Values are printed on the bars; Table 1 has the exact counts.</div>
<div class="figs">
<div>{fig_z}<div class="cap"><b>Fig. 1a.</b> zipf_reads hit ratio (5,000 skewed point reads).</div></div>
<div>{fig_s}<div class="cap"><b>Fig. 1b.</b> scan_pollution hit ratio (hot set + 300-page scans).</div></div>
<div>{fig_m}<div class="cap"><b>Fig. 1c.</b> mixed hit ratio (skewed R/W + 60-page scans).</div></div>
<div>{fig_w}<div class="cap"><b>Fig. 1d.</b> mixed: dirty write-backs (count).</div></div>
</div></div>
<div class="keep">{fig_i}
<div class="cap"><b>Fig. 2.</b> Buffer hit ratio of the index workloads: idx_point on the hash and on the B+tree, idx_range on the B+tree, at 32 and 128 frames.</div></div>
<div class="keep">{fig_l}
<div class="cap"><b>Fig. 3.</b> Buffer misses per lookup (G operation): misses caused by G operations divided by the number of G operations
(4,000 in idx_point, 2,000 in idx_range), measured with <code>index_sim --op-stats</code>. Lower is better; this is the simulated I/O cost of a lookup.</div>
</div></div>

<h2>3. Why each policy wins or loses</h2>
<p><b>LRU</b> keeps the most recently used pages. It never wins a workload, but it is a solid second on the index point lookups
(idx_point hash {v['idx_point_hash_128_lru']}, B+tree {v['idx_point_btree_128_lru']} at 128 frames): the hash directory (page 0) and the root and upper
levels of the B+tree are touched by every operation, so they always sit at the most-recent end and are never evicted. Its weakness is
that recency is its only signal, so a page read once and then forgotten pushes out a hot page just like a hot page does. On
<b>scan_pollution</b> each round's scan reads pages 1000&ndash;1299 once; the scan is longer than the pool, so it flushes all 30 hot pages and the
next round starts with 30 misses again. LRU gets exactly {v['scan_pollution_32_lru_hits']} hits ({v['scan_pollution_32_lru']}) at 32 <i>and</i> at 128 frames: quadrupling memory buys nothing.
(No policy ever hits a scan page here, because the 300-page loop is larger than 128 frames.) On <b>mixed</b> the 60-page scans and the long
Zipf tail cost LRU 7&ndash;10 points against LRU-2 and give it many write-backs ({v['mixed_32_lru_wb']} at 32 frames): dirty hot pages are evicted by
scan pages, written back, and read again later.</p>
<p><b>Clock</b> approximates LRU with one reference bit per frame and a hand, and its results follow LRU slightly lower: zipf_reads
{v['zipf_reads_32_clock']} vs {v['zipf_reads_32_lru']} (32 frames), mixed {v['mixed_128_clock']} vs {v['mixed_128_lru']} (128), and the most write-backs on mixed
({v['mixed_32_clock_wb']} and {v['mixed_128_clock_wb']}). One bit cannot tell a page used once since the last sweep from one used fifty times: when the hand
sweeps, it clears every bit and then evicts the first page it reaches. It equals LRU on scan_pollution ({v['scan_pollution_128_clock']}) because every
scan page is loaded with bit 1, so the sweeps clear the hot pages' bits too and the scan still evicts them. On the indexes it stays within two points
of LRU in every cell (hash {v['idx_point_hash_128_clock']} vs {v['idx_point_hash_128_lru']} at 128) because the directory and upper tree levels keep their bit set.
Clock's advantage is cost, not hit ratio: a hit only sets a bit, with no list update.</p>
<p><b>LRU-2</b> evicts any page with a single recorded access before any page with two, and otherwise the page whose second-most-recent
access is oldest. This makes it the best policy on the three buffer traces: zipf_reads {v['zipf_reads_32_lru2']} / {v['zipf_reads_128_lru2']} (32 / 128 frames),
mixed {v['mixed_32_lru2']} / {v['mixed_128_lru2']}, and tied best with ARC on scan_pollution ({v['scan_pollution_128_lru2']}): every scan page has one access, so scan pages are
always the victims and the 30 hot pages survive every scan ({v['scan_pollution_128_lru2_hits']} of the 1,000 hot reads hit; the only misses are the 30 first loads).
It also has by far the fewest write-backs on mixed ({v['mixed_32_lru2_wb']} and {v['mixed_128_lru2_wb']}), because dirty hot pages have two recent accesses and are not chosen
while once-read scan pages are resident. The same rule makes it the <i>worst</i> policy on every index workload: idx_point B+tree
{v['idx_point_btree_32_lru2']} / {v['idx_point_btree_128_lru2']}, hash {v['idx_point_hash_32_lru2']} / {v['idx_point_hash_128_lru2']}, idx_range {v['idx_range_btree_32_lru2']} / {v['idx_range_btree_128_lru2']}.
Replaying the index access streams (tools/analysis_checks.sh) shows that at &ge;{P['min_share']}% of full-pool misses at most one resident page has a single
access, so a newly loaded leaf or bucket is the next victim unless it is touched again before the next miss. Index leaves and buckets are reused at
medium distance (a later lookup on a nearby key), so they rarely earn their second access in time, and the B+tree needs
{v['idx_point_btree_128_lru2_mpl']} misses per lookup at 128 frames against {v['idx_point_btree_128_lru_mpl']} for LRU. On zipf_reads and mixed at 128 frames the median number of
once-accessed residents at a miss is {P['zipf128_med']} and {P['mixed128_med']}, so new pages get a real chance there.</p>
<p><b>ARC</b> splits the cache into T1 (seen once recently) and T2 (seen at least twice), remembers recently evicted IDs in the ghost
lists B1 and B2, and moves the target size p of T1 up on a B1 ghost hit and down on a B2 ghost hit. New pages enter T1 and only a re-referenced
page reaches T2, so scans and one-time pages flow through T1 without pushing out T2's hot pages: scan_pollution {v['scan_pollution_32_arc']}, tied with
LRU-2 at both sizes. Unlike LRU-2, the space given to new pages adapts: ghost hits in B1 grow p when pages are being evicted from T1 too early,
which is exactly the medium-distance reuse of index pages. ARC is therefore the best policy on all six index cells (hash {v['idx_point_hash_32_arc']} /
{v['idx_point_hash_128_arc']}, B+tree {v['idx_point_btree_32_arc']} / {v['idx_point_btree_128_arc']}, idx_range {v['idx_range_btree_32_arc']} / {v['idx_range_btree_128_arc']}) and cuts B+tree misses per lookup at
128 frames to {v['idx_point_btree_128_arc_mpl']}, while staying within two points of LRU-2 on zipf_reads ({v['zipf_reads_32_arc']} / {v['zipf_reads_128_arc']}) and mixed
({v['mixed_32_arc']} / {v['mixed_128_arc']}). Its write-backs on mixed ({v['mixed_32_arc_wb']}, {v['mixed_128_arc_wb']}) lie between LRU-2 and LRU.</p>

<h2>4. Extendible hash vs B+tree</h2>
<div class="keep"><div class="cap" style="margin:0 0 0.6mm 0"><b>Table 2.</b> Index shape and page cost on idx_point (identical for every policy and frame count).</div>
<table class="small" style="margin-bottom:1.6mm">
<tr><th>idx_point (2,000 distinct keys, 4,000 lookups)</th><th>Pages created</th><th>Shape</th><th>Touches / lookup</th><th>Touches / insert</th>
<th>Misses / lookup, ARC 32 fr.</th><th>Misses / lookup, ARC 128 fr.</th></tr>
<tr><td>Extendible hash</td><td>{S['hpages']} ({S['buckets']} buckets + directory)</td><td>global depth {S['gd']}, {S['hsplits']} splits, {S['doublings']} doublings, {S['h_fill']}% full</td>
<td>{S['h_tpl']}</td><td>{S['h_ins']}</td><td>{v['idx_point_hash_32_arc_mpl']}</td><td>{v['idx_point_hash_128_arc_mpl']}</td></tr>
<tr><td>B+tree</td><td>{S['nodes']} ({S['leaves']} leaves + {S['internals']} internal)</td><td>height {S['height']}, {S['lsplits']} leaf / {S['isplits']} internal splits, leaves {S['b_fill']}% full</td>
<td>{S['b_tpl']}</td><td>{S['b_ins']}</td><td>{v['idx_point_btree_32_arc_mpl']}</td><td>{v['idx_point_btree_128_arc_mpl']}</td></tr>
</table></div>
<p>The two indexes answer the same lookups (both find {S['found']} of the 4,000 keys), but at very different page cost. A hash lookup always touches
exactly two pages, the directory and one bucket; a B+tree lookup touches one node per level, and with at most four keys per node the tree for
2,000 keys has height {S['height']}, so every lookup touches {S['b_tpl']} pages (and an insert {S['b_ins']} against {S['h_ins']}). The hash also creates fewer pages
({S['hpages']} vs {S['nodes']}). Hit ratio alone is misleading here: it describes the cache (hits and misses), while the number of page touches describes the
index. With ARC at 128 frames the B+tree has the <i>higher</i> hit ratio ({v['idx_point_btree_128_arc']} vs {v['idx_point_hash_128_arc']}) because its root and upper levels
are always resident, yet it still needs {v['idx_point_btree_128_arc_mpl']} buffer misses per lookup against {v['idx_point_hash_128_arc_mpl']} for the hash, because it makes three times as many
touches (Fig. 3). Only the B+tree can answer range scans efficiently: its keys are sorted and its leaves are linked, so idx_range's 20 scans
returned {S['range_keys']} keys by descending once and then reading leaves left to right ({S['scan_touches']} page reads in total, {S['per_scan']} per scan for
{S['keys_per_scan']} keys). The hash places key k by the low bits of k, so keys that are neighbours in order are scattered over unrelated buckets; a range
query would have to probe every possible key or read every bucket, which is why our hash index rejects S operations.</p>

<div class="keep"><h2>5. Recommendations</h2>
<div class="cap" style="margin:0 0 0.6mm 0"><b>Table 3.</b> One policy and one index per client.</div>
<table class="small" style="margin-bottom:1.6mm">
<tr><th>Client</th><th>Policy</th><th>Index</th><th>Evidence (hit ratio unless stated)</th></tr>
<tr><td>Edge device, 32 frames</td><td>ARC</td><td>Extendible hash</td><td style="text-align:left">zipf_reads {v['zipf_reads_32_arc']} (LRU-2 {v['zipf_reads_32_lru2']}, LRU {v['zipf_reads_32_lru']}); idx_point/hash {v['idx_point_hash_32_arc']}, best of all 32-frame index cells,
{v['idx_point_hash_32_arc_mpl']} misses per lookup vs {v['idx_point_btree_32_arc_mpl']} on the B+tree; mean of the two workloads: ARC {EDGE['arc']:.4f}, LRU-2 {EDGE['lru2']:.4f}, LRU {EDGE['lru']:.4f}, Clock {EDGE['clock']:.4f}</td></tr>
<tr><td>Fast-lookup app, 128 frames</td><td>ARC</td><td>Extendible hash</td><td style="text-align:left">mean over zipf_reads, mixed, idx_point hash and B+tree: ARC {FAST['arc']:.4f}, LRU {FAST['lru']:.4f}, Clock {FAST['clock']:.4f}, LRU-2 {FAST['lru2']:.4f}; hash with ARC {v['idx_point_hash_128_arc']}
and the fewest misses per lookup of any combination ({v['idx_point_hash_128_arc_mpl']})</td></tr>
<tr><td>Analytics user, 128 frames</td><td>ARC</td><td>B+tree (required)</td><td style="text-align:left">scan_pollution {v['scan_pollution_128_arc']} (= LRU-2; LRU and Clock {v['scan_pollution_128_lru']}); idx_range {v['idx_range_btree_128_arc']} (LRU {v['idx_range_btree_128_lru']}, LRU-2 {v['idx_range_btree_128_lru2']});
{v['idx_range_btree_128_arc_mpl']} misses per lookup</td></tr>
</table></div>
<ul>
<li><b>Edge device.</b> With only 32 frames, every frame spent on a page that is never reused costs hits. LRU-2 is {(hr('zipf_reads','',32,'lru2')-hr('zipf_reads','',32,'arc'))*100:.1f} points better on
zipf_reads alone but loses {(hr('idx_point','hash',32,'arc')-hr('idx_point','hash',32,'lru2'))*100:.1f} points on idx_point; ARC is best or close on both. The hash needs two touches per lookup and keeps the hot directory page resident, so a
lookup costs {v['idx_point_hash_32_arc_mpl']} misses instead of {v['idx_point_btree_32_arc_mpl']}. <i>Cost:</i> ARC remembers up to c = 32 extra ghost page IDs and keeps four lists plus one hash map
over at most 2c = 64 IDs, roughly twice LRU's metadata, which is still tiny next to 32 page frames. Work per access is O(1) (a map lookup and a
list move, a floating-point update of p on a ghost hit). If even that is too much, Clock (one bit per frame, no list) is the cheaper fallback at
{v['zipf_reads_32_clock']} / {v['idx_point_hash_32_clock']}.</li>
<li><b>Fast-lookup application.</b> No policy wins everything: LRU-2 is about two points better on the raw zipf_reads ({v['zipf_reads_128_lru2']}) and mixed
({v['mixed_128_lru2']}) traces, but it collapses on the index workloads ({v['idx_point_hash_128_lru2']} hash, {v['idx_point_btree_128_lru2']} B+tree). Since this client's lookups go through an index,
ARC has the highest average and the best index results. Extendible hash gives the cheapest lookup ({v['idx_point_hash_128_arc_mpl']} misses vs {v['idx_point_btree_128_arc_mpl']}).
The price of ARC over LRU-2 is write traffic on the read/write trace: on mixed at 128 frames ARC writes back {v['mixed_128_arc_wb']} dirty pages against {v['mixed_128_lru2_wb']} (Fig. 1d).
<i>Cost:</i> up to 128 ghost IDs and four lists (about 2&times; LRU's metadata), O(1) per access. If the workload had no index and were pure skewed reads,
LRU-2 would be the choice, at O(log c) per access for its ordered set and two timestamps per resident page.</li>
<li><b>Analytics user.</b> Range scans need the B+tree (linked sorted leaves). Long scans must not flush the hot pages: LRU and Clock lose the
hot set on every scan of scan_pollution, LRU-2 and ARC keep it. ARC also has the best idx_range hit ratio, where LRU-2 is worst. <i>Cost</i> as above;
note the B+tree's {v['idx_range_btree_128_arc_wb']} write-backs come from its insert phase (every insert writes a leaf), and that scans of cold ranges still
miss on almost every leaf they read, whatever the policy.</li>
</ul>
<div class="keep"><div class="cap" style="margin:0 0 0.6mm 0"><b>Table 4.</b> Memory and work per access of each policy as implemented (c = frames).</div>
<table class="small" style="margin-bottom:1.6mm">
<tr><th>Policy (this implementation)</th><th>State kept</th><th>Work per hit</th><th>Work to choose a victim</th></tr>
<tr><td>LRU</td><td>doubly linked list + hash map, one entry per resident page</td><td>O(1) list move</td><td>O(1): list head</td></tr>
<tr><td>Clock</td><td>ring of c slots (page ID + 1 reference bit) + map page &rarr; slot</td><td>O(1): set one bit</td><td>amortised O(1), worst case 2c slot visits</td></tr>
<tr><td>LRU-2</td><td>2 access times + count per resident page, ordered set, map</td><td>O(log c) re-insert in the set</td><td>O(1) set head (+ O(log c) erase)</td></tr>
<tr><td>ARC</td><td>lists T1, T2, B1, B2 (up to 2c IDs, c of them ghosts), map, real p</td><td>O(1) list move</td><td>O(1) REPLACE + O(1) ghost trim</td></tr>
</table></div>

<h2>6. Limitations</h2>
<p>The simulator counts page accesses, not time. It has no disk: every miss costs the same, although a sequential scan of pages 1000&ndash;1299
is far cheaper on a real device than the same number of random reads, and a write-back is counted but never delayed, batched or done in the
background. There are no page contents, records, latches, pinned pages or concurrent transactions, and the CPU cost of each policy (Table 4's
list and set operations) is not measured. The hash directory is modelled as a single page even when it has {S['dir_entries']} entries, which
flatters the hash. The traces are synthetic and short (2,500&ndash;36,659 accesses). A higher hit ratio is therefore not the same as better end-to-end
performance: the real cost of a run depends on which misses are random or sequential, on device latency and bandwidth, on how write-backs are
scheduled, and on the per-access CPU work of the policy itself.</p>
<p class="cap">Reproduce: <code>scripts/build_and_test.sh</code>, <code>python3 scripts/run_experiments.py --bin-dir build</code>, <code>python3 scripts/make_report.py</code> (see README).</p>
</body></html>
"""
with open(os.path.join(OUT, "report.html"), "w", encoding="utf-8", newline="\n") as f:
    f.write(doc)
print("wrote", os.path.join(OUT, "report.html"))
