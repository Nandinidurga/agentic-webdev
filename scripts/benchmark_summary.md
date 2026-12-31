# Empirical Ablation Benchmark Results

| Configuration | Runs | First-Pass Pass Rate | Final Pass Rate | Avg Attempt-1 Errors | Avg Final Errors | Avg Route Coverage | Avg Files | Login Inclusion | Stub Rate | Avg Latency (s) | Avg Attempts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `baseline_single_pass` | 8 | 75.0% | 75.0% | 0.50 | 0.50 | 100.0% | 11.6 | 100.0% | 0.0% | 42.52 | 1.00 |
| `pipeline_no_rag` | 8 | 50.0% | 62.5% | 0.25 | 0.12 | 75.0% | 9.2 | 75.0% | 0.0% | 86.85 | 1.38 |
| `full_agentic_system` | 8 | 62.5% | 87.5% | 0.50 | 0.12 | 100.0% | 11.8 | 100.0% | 0.0% | 50.74 | 1.62 |
