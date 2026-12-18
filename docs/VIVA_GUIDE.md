# PageForge Lite — viva and demo guide

This is a study guide, not part of the 4–5 page report. Every team member is
expected to explain every policy and both indexes, so work through it with the
code open. **Before the viva, each member should trace tiny.trace with ARC on
paper themselves** and only then compare with `docs/ARC_tiny_worksheet.md`.

---

## 1. 15-minute demo plan

| Time | What to show | Command (Linux/WSL; add `.exe` on Windows) |
|---|---|---|
| 0–1 | Repo layout, one-line summary: page IDs only, no disk | `ls`, README "What is simulated" table |
| 1–3 | Build from scratch + tests | `bash scripts/build_and_test.sh build` (107/107) |
| 3–5 | Gate A: tiny.trace, all four policies | `for p in lru clock lru2 arc; do ./build/sim traces/tiny.trace 3 $p; done` |
| 5–7 | ARC on paper: walk 6 rows of the worksheet (#4–#8, #11) | `docs/ARC_tiny_worksheet.md` |
| 7–9 | Hash tiny dump: point at the split `1 W, 3 W, 0 W` | `./build/index_sim traces/idx_tiny_hash.ops hash 3 lru --dump` |
| 9–11 | B+tree tiny dump: point at `7 W, 3 W, 8 W, 9 W` (leaf, parent, new internal, new root) and the scan `9 R 3 R 2 R 4 R 5 R 6 R` | `./build/index_sim traces/idx_tiny_btree.ops btree 3 lru --dump` |
| 11–12 | One large run | `./build/index_sim traces/idx_point.ops btree 128 arc` |
| 12–14 | Report: Fig. 2 + Table IV (plain traces), Table V + Fig. 3 (hash vs B+tree), Table VII + Section VI-C (recommendations) | `report/PageForge_Lite_Report.pdf` |
| 14–15 | Questions | |

Diff the dumps live if asked:

```bash
./build/index_sim traces/idx_tiny_btree.ops btree 3 lru --dump | head -n -2 \
  | diff - <(grep -v '^#' expected/idx_tiny_btree_page_accesses.txt) && echo identical
```

---

## 2. The buffer pool core (`src/buffer_pool.cpp`)

`BufferPool::Access(page, R|W)`:

1. **Resident → hit.** `hits++`, `policy.RecordAccess(page)`, a W sets dirty.
2. **Not resident → miss.** `misses++`, `policy.BeforeLoad(page)`.
   If the pool is full: `victim = policy.Evict()`, `evictions++`,
   `writebacks++` if the victim was dirty, drop it, `policy.Remove(victim)`.
   Then load the page (dirty iff W) and `policy.RecordAccess(page)`.

Rules worth saying out loud:
* A **read never clears dirty**. Only eviction clears it (the page leaves).
* A page re-loaded after eviction by a read is **clean**.
* **No final flush**: dirty pages still resident at the end are not counted.
* Once the pool is full it stays full, so `evictions = misses − frames` on all
  our large runs (the experiment script checks this for all 48).

Tiny example (1 frame): `1W 2R 1R` → miss (1 dirty), miss (evict dirty 1 → 1 write-back), miss (evict clean 2) → 0 hits, 3 misses, 2 evictions, 1 write-back.

---

## 3. The four policies

### LRU (`src/lru_policy.cpp`)
* List from least to most recent + hash map page → list node. Hit or load moves the page to the back. Victim = front.
* O(1) per access. Memory: one list node + map entry per resident page.
* Weakness: a scan larger than the pool flushes everything (scan_pollution: 850 hits at 32 **and** 128 frames).

### Clock (`src/clock_policy.cpp`)
* N slots in a ring, one reference bit each, hand starts at slot 0.
* Filling: slots 0, 1, 2, … in order. Hit: set bit = 1, **hand does not move**.
* Evict: at the hand, bit 1 → clear it, advance; bit 0 → victim. The new page takes **that slot** with bit 1 and the hand moves **one past it**.
* Example, 3 frames, `1 2 3 4`: all bits 1, hand clears 0,1,2, wraps to slot 0 (bit now 0) → evict 1; 4 goes in slot 0; hand = 1.
* Cheap hits (one bit), approximates LRU; on our data slightly worse than LRU.

### LRU-2 (`src/lru2_policy.cpp`)
* Keep the last two access times per resident page; time = 0-based access index.
* Victim: pages with < 2 accesses first (earliest first access), else the page with the oldest **second-most-recent** access.
* History is deleted on eviction; a reloaded page is a fresh single-access page.
* Implementation: `std::set` ordered by (class, time), so victim = `begin()`; O(log c) per access.
* Example, 2 frames `1 1 2 3`: 1 has two accesses, 2 has one → 3 evicts 2.
* Why it fails on the indexes: in ≥98.8% of full-pool misses at most one resident page has a single access (tools/analysis_checks.sh), so a new leaf/bucket is evicted at the next miss unless touched again first.

### ARC (`src/arc_policy.cpp`)
* T1: resident, seen once recently. T2: resident, seen ≥ 2 times. B1/B2: **ghosts** (IDs only) of pages evicted from T1/T2. `p` = target size of T1, a **double**, starts 0.
* Case I (hit in T1 or T2): move to MRU of T2.
* Case II (ghost in B1 — a miss): `p = min(c, p + max(|B2|/|B1|, 1))`, REPLACE, page → MRU T2.
* Case III (ghost in B2 — a miss): `p = max(0, p − max(|B1|/|B2|, 1))`, REPLACE, page → MRU T2.
* Case IV (new page): if `|T1|+|B1| = c`: if `|T1| < c` drop LRU of B1 and REPLACE, else drop LRU of T1 (**an eviction without a ghost**). Otherwise, if the total of all four lists ≥ c: if it equals 2c drop LRU of B2; REPLACE. Page → MRU T1.
* REPLACE: if T1 not empty and (`|T1| > p` or (incoming in B2 and `|T1| = p`)) move LRU T1 → B1, else LRU T2 → B2.
* Counting: a page leaving T1/T2 is one eviction (+ write-back if dirty). Trimming a ghost is **not** an eviction.
* Why we need `BeforeLoad`: the adaptation and REPLACE depend on whether the incoming page is a ghost; the pool tells ARC before calling `Evict()`.
* Integer division would be wrong: `Arc.PIsRealValuedOnGhostHits` builds a case with |B2|=3, |B1|=2 so p grows by 1.5. A mutation test showed that this is the only test that catches integer p.

---

## 4. Extendible hash (`src/extendible_hash.cpp`)

* Directory = page 0, 2^global_depth slots. Bucket = 4 keys. hash(k) = k; slot = low global_depth bits.
* Start: global depth 1, slot 0 → page 1, slot 1 → page 2, local depth 1 each; next page 3. No accesses at creation.
* **Get**: R 0, R bucket. **Delete**: R 0, then W bucket if found, else R bucket.
* **Insert**: R 0; duplicate → W bucket, stop; room → W bucket, stop; full → split, then retry from R 0.
* **Split** of bucket with local depth d: if d = global depth, double the directory (copy lower half into upper half), global depth +1. New bucket gets the next page ID. Keys with bit d = 1 move. Slots that pointed to the old bucket and have bit d set point to the new one. Both local depths become d+1. Accesses: **W old, W new, W dir**.
* **Local vs global depth**: global depth = how many bits the directory uses; local depth = how many bits this bucket's keys really share. A bucket with local depth d is pointed to by 2^(global − d) directory slots (aliases). Doubling is only needed when the splitting bucket has local = global.
* Tiny example: 4, 8, 12, 16 all go to page 1 (low bit 0). Inserting 20: split #1 doubles to depth 2, new page 3, but bit 1 of all five keys is 0 → nothing moves (stream `0 R, 1 W, 3 W, 0 W`). Retry: page 1 still full, local 2 = global 2 → double to depth 3, new page 4, bit 2: 4, 12 (and later 20) move (stream `0 R, 1 W, 4 W, 0 W`). Retry: 20 → slot 100 → page 4 → `0 R, 4 W`. Result `hash,3,4,2,2,1,30`.

## 5. B+tree (`src/bplus_tree.cpp`)

* Node = 4 keys max. Child index = number of keys ≤ k (`upper_bound`). Root starts as an empty leaf on page 1; next page 2.
* **Get**: R every node root → leaf. **Insert**: R internal nodes, W leaf; duplicate → stop.
* **Leaf split** (5 keys): left keeps 3, new right leaf gets 2 + old next pointer; left.next = right; copy right's first key up. Access **W new leaf**.
* **Internal step**: **W parent**, insert separator after the left child pointer. If the parent has 5 keys: left keeps 2 keys/3 children, middle key moves up, new right gets 2 keys/3 children, **W new node**, repeat upward. Root split → new root with one key, **W new root**. IDs in creation order: leaf, internal, root.
* **Delete** (lazy): R internal nodes, W leaf if found (erase) else R leaf. No merging, separators stay.
* **Range scan** `S lo hi`: descend like a Get for lo; count keys in [lo, hi]; if every key of the leaf is ≤ hi and there is a next leaf, R it and continue (also when the leaf is empty); stop at the first key > hi.
* Tiny example after inserting 1..17: root 9 {10} → 3 {4, 7} and 8 {13, 16} → leaves 1[1,2,3] 2[4,5,6] 4[7,8,9] 5[10,11,12] 6[13,14,15] 7[16,17]. `S 5 12` reads `9 3 2 4 5 6` (6 is read because leaf 5 ended at 12 ≤ hi) and counts 8 keys.
* Height counts levels, so the empty root leaf has height 1. Creating a new root is **not** an internal split.

---

## 6. Results to remember (from `results/experiments.csv`)

* tiny: LRU 4 hits, Clock 3, LRU-2 9, ARC 6.
* scan_pollution: LRU = Clock = 0.3400 at both 32 and 128; LRU-2 = ARC = 0.3880 (970/1000 hot reads hit). Scan pages never hit for anyone (300 > 128).
  Per round (`results/logs/scan_rounds.txt`): every scan evicts all 30 hot pages under LRU/Clock (30 misses each round, 150 total); under LRU-2/ARC all 30 survive every scan.
* ARC's p on scan_pollution stays **0** the whole run (no ghost hits: the 300-page scan cycle is longer than the ghost lists). ARC's scan resistance there comes from T1/T2, not from adapting p. On the index workloads it does adapt: e.g. B+tree idx_point at 128 frames has 1,866 B1 and 489 B2 ghost hits, mean p 6.3 (`results/logs/arc_ghosts.txt`).
* zipf_reads / mixed: LRU-2 best (0.5718 / 0.7606; 0.4140 / 0.5222), ARC second; LRU-2 fewest write-backs on mixed (162 / 88).
* Index workloads: ARC best in all 6 cells; LRU-2 worst (B+tree 128: 0.5360 vs ARC 0.7758).
* Hash: 2 touches/lookup, 711 pages; B+tree: height 6, 6 touches/lookup, 936 pages. Misses per lookup (ARC, 128): 0.41 vs 1.25.
* Recommendations: edge → ARC + hash; fast lookup → ARC + hash; analytics → ARC + B+tree.

---

## 7. Likely examiner questions

**Why does hit ratio differ between `sim` and `index_sim` if they share the pool?** They get different access streams. We proved they share the pool: replaying an index's `--dump` through `sim` gives the identical buffer line (24/24, `results/logs/analysis_checks.txt`).

**Why is the dump the same for every policy?** The index decides which pages it touches from its keys only; the buffer pool only decides hit or miss. A test checks this for 1/32/128 frames and all policies.

**Is a ghost hit a hit?** No. The page is not resident, so it is a miss and is loaded; the ghost only adapts p and sends the page to T2.

**Does trimming B1/B2 count as an eviction?** No, ghosts hold no frame. Only a page leaving T1/T2 is an eviction.

**Why can Clock be worse than LRU?** One bit loses the order of use; after a full sweep every bit is 0 and the hand evicts whichever page it reaches.

**Why does LRU-2 beat ARC on zipf but lose badly on the B+tree?** It strongly protects pages with two accesses, ideal for stable hot pages, but a new page gets almost no probation (usually it is the only single-access resident and is evicted at the next miss), which hurts medium-distance reuse of index pages. ARC adapts T1's size with p.

**Why is the B+tree height 6 for 2,000 keys?** Max 4 keys per node (fan-out ≤ 5), and nodes after splits are only about 60–75% full: 682 leaves → ~254 internal nodes over 5 internal levels.

**Why can't the hash do range scans?** It places keys by their low bits, so keys adjacent in order are in unrelated buckets and there is no order to follow.

**Why is `evictions = misses − frames`?** Each policy fills the pool once (frames loads into free frames); after that every miss evicts exactly one page.

**What happens on bad input?** Diagnostic on stderr, non-zero exit, empty stdout (CLI tests cover bad policy, zero frames, malformed lines, `S` on hash, unknown flag).

**Complexity?** LRU O(1), Clock O(1) hit / amortised O(1) victim, LRU-2 O(log c), ARC O(1). Hash get O(1) page touches (2), B+tree O(height). Hash split O(directory size) for doubling.

**Pitfalls we avoided:** integer p in ARC; forgetting the |T1| = c drop case; keeping LRU-2 history after eviction; moving the Clock hand on hits; emitting a bucket read for the failed insert attempt; counting a new root as an internal split; skipping the next-leaf read when a leaf ends exactly at hi; counting directory aliases as buckets.

---

## 8. How the tests are organised

* `tests/test_buffer_pool.cpp` — dirty/write-back/no-flush rules, one frame, coherence.
* `tests/test_policies.cpp` — exact victims; LRU/Clock/LRU-2 vs naive oracles on random traces.
* `tests/test_arc.cpp` — all 24 worksheet steps (lists, p, victims), drop case, fractional p, invariants.
* `tests/test_hash.cpp`, `tests/test_bplus_tree.cpp` — exact access streams, splits, scans, set-reference models.
* `tests/test_integration.cpp` — official files, sizes, determinism, policy-independent streams.
* `tests/cli/` — the instructor-facing command lines.

Mutation check (done once during development): six injected bugs (integer p, LRU-2 history kept, no next-leaf read, Clock hand not advanced, no write-back counting, hash split order) were each caught by the suite.
