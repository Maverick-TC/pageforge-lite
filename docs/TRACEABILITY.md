# Requirement traceability

Each requirement from the project brief (`Project 15%_1.docx`) mapped to where it
is implemented and how it is verified. "Hidden" = the instructor's expected
values for the large files are not available to us; our checks cannot prove them.

| # | Requirement (brief) | Implementation | Verification / artifact |
|---|---|---|---|
| 1 | `sim <trace> <frames> <policy>`, one CSV line, ratio 4 decimals | `apps/sim_main.cpp`, `src/output.cpp` | CLI tests `cli_tiny_*`; `Output.RatioHasExactlyFourDecimals` |
| 2 | Trace format `<page> <R|W>`, `#` comments | `src/trace_reader.cpp` | `TraceReader.*`, `cli_sim_malformed` |
| 3 | Hit/miss/eviction/write-back rules, no final flush | `src/buffer_pool.cpp` | `BufferPool.*` (dirty on hit/load, reload clean, no flush, coherence) |
| 4 | One policy interface, loop unchanged across policies | `include/pageforge/replacement_policy.h`, `src/policy_factory.cpp` | `PolicyFactory.*`; `BufferPool::Access` has no policy branches |
| 5 | LRU | `src/lru_policy.cpp` | `Lru.*`, oracle test, Gate A `lru,3,4,20,17,4,0.1667` |
| 6 | Clock (fill order, hand at 0, slot reuse, hand +1) | `src/clock_policy.cpp` | `Clock.*`, oracle test, Gate A `clock,3,3,21,18,4,0.1250` |
| 7 | LRU-2 (cold first by first access, then oldest penultimate, history dropped) | `src/lru2_policy.cpp` | `Lru2.*`, oracle test, Gate A `lru2,3,9,15,12,3,0.3750` |
| 8 | ARC (four cases, real p, ghosts, |T1|=c drop counted) | `src/arc_policy.cpp` | `Arc.*` (24 worksheet steps, drop case, fractional p, invariants), Gate A `arc,3,6,18,15,4,0.2500` |
| 9 | Draw ARC lists for tiny.trace before coding | `docs/ARC_tiny_worksheet.md` (written before `arc_policy.cpp`, see Git history) | Members must still do the paper exercise themselves |
| 10 | `index_sim <ops> <hash|btree> <frames> <policy> [--dump]`, two lines | `apps/index_sim_main.cpp` | `cli_hash_*`, `cli_btree_*` |
| 11 | Same buffer pool/policies for indexes, every touch is one access | `include/pageforge/page_access.h` | dump replay through `sim` = identical buffer line (24/24, `results/logs/analysis_checks.txt`) |
| 12 | Extendible hash: page 0 dir, 4-key buckets, start state, get/insert/delete accesses | `src/extendible_hash.cpp` | `Hash.*` |
| 13 | Hash split/doubling, W old, W new, W dir, retry | `src/extendible_hash.cpp` | `Hash.RepeatedSplitsWithDoublingMatchBrief`, `Hash.SplitWithoutDoubling…` |
| 14 | Tiny hash dump and `hash,3,4,2,2,1,30` | — | `cli_hash_dump_*` (4 policies × 1/3/64 frames), `Hash.TinyOpsFileMatchesExpectedDump` |
| 15 | B+tree: 4 keys, upper_bound routing, root leaf page 1 | `src/bplus_tree.cpp` | `BPlusTree.StartIsOneEmptyRootLeaf…`, `RootLeafOperations…` |
| 16 | Leaf split 3/2, internal split 2/1/2, new root, page-ID order, access order | `src/bplus_tree.cpp` | `BPlusTree.FirstLeafSplit…`, `LeafSplitWrites…`, `InternalSplitAndNewRootPageOrder` |
| 17 | Lazy delete, range scan via linked leaves (next-leaf rule) | `src/bplus_tree.cpp` | `BPlusTree.RangeScanBounds…`, `LazyDeleteLeavesEmptyLeaf…`, set-reference test |
| 18 | Tiny B+tree dump and `btree,3,9,5,1,1,8,56` | — | `cli_btree_dump_*`, `BPlusTree.TinyOpsFileMatchesExpectedDump` |
| 19 | No range scan on hash | `apps/index_sim_main.cpp` | `cli_index_hash_range` |
| 20 | Large files: exact hidden results | all of the above | **Hidden.** Self-checks only: independent Python model equals C++ on all traces (`results/logs/reference_model_crosscheck.txt`), invariants, determinism |
| 21 | C++17, STL, GoogleTest only | `CMakeLists.txt` (`CXX_STANDARD 17`, extensions off) | builds with GCC 15 (Linux) and MinGW GCC 16 (Windows) |
| 22 | One CMake command builds; clean under ASan | `CMakeLists.txt` option `PAGEFORGE_ENABLE_ASAN` | `results/logs/asan_build_and_test.log` (107/107), `results/logs/asan_experiments_validation.txt` |
| 23 | 48 scripted runs | `scripts/run_experiments.py` | `results/experiments.csv` (48 unique validated rows), `results/validation.txt` |
| 24 | Report 4–5 pages: table of 48 runs, ≥3 graphs, paragraph per policy, index comparison, recommendation per client with costs, one limitation | `scripts/make_report.py` | `report/PageForge_Lite_Report.pdf` (IEEE template layout: 5 pages + 1-page appendix; Fig. 1 architecture, Figs. 2–4 data graphs; Tables I–VII; all 48 runs in Appendix Table VIII; policies Section VI-A, index comparison V-C/VI-B, recommendations VI-C, limitations VII) |
| 25 | Git commit after each step | Git history | `git log` (core+LRU, policies, hash, B+tree, tests, experiments, report, docs) |
| 26 | Individual viva | `docs/VIVA_GUIDE.md` | — |
