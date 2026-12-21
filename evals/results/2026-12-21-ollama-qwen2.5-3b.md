# Eval run: ollama / qwen2.5:3b / 2026-12-21

| Case | Valid | Grounded | Critical OK | Mislabeled | Diag. first | Cause chars | Seconds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ext4-readonly | ✅ | 100% | ❌ | 1 | ✅ | 132 | 30.7 |
| disk-full | ✅ | 100% | ❌ | 0 | ✅ | 124 | 25.3 |
| healthy-ssh-noise | ✅ | 100% | ✅ | 0 | ✅ | 127 | 32.5 |

**Valid:** 3/3  
**Critical OK:** 1/3  
**Mislabeled commands:** 1  
**Mean seconds per case:** 29.5
