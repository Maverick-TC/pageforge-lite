# Evidence logs

| File | What it shows |
|---|---|
| `environment.txt` | Compiler, CMake and kernel used for the Linux (WSL Ubuntu) runs |
| `ctest_release.log` | Release build: 107/107 CTest tests passed (59 GoogleTest + 48 CLI) |
| `asan_build_and_test.log` | Fresh `-DPAGEFORGE_ENABLE_ASAN=ON` build (ASan + UBSan, LeakSanitizer on): 107/107 passed, Gate A rows printed |
| `asan_experiments_validation.txt`, `asan_experiments.csv` | Tiny gates + all 48 experiment workloads run with the ASan binaries: every run exited 0 with empty stderr; numbers identical to Release |
| `reference_model_crosscheck.txt` | `sim` vs the independent Python model `tools/ref_model.py` on all four traces at 3/32/128 frames: 48/48 identical |
| `analysis_checks.txt` | `tools/analysis_checks.sh`: index `--dump` replayed through `sim` gives the same buffer line (24/24); LRU-2 probation measurement used in the report |
| `ctest_windows_mingw.log` | Windows (MSYS2 MinGW) build compiles with 0 warnings, but on this PC Windows Smart App Control blocks freshly built unsigned test/index executables, so CTest test discovery fails with "Abnormal exit". This is a machine policy, not a test failure; all test runs were done in WSL. |
