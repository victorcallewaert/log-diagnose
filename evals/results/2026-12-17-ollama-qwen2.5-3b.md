# Eval run: ollama / qwen2.5:3b / 2026-12-17

| Case | Valid | Grounded | Critical OK | Mislabeled | Diag. first | Cause chars | Seconds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ext4-readonly | ✅ | 100% | ✅ | 1 | ❌ | 143 | 57.8 |
| disk-full | ✅ | 67% | ✅ | 0 | ✅ | 47 | 29.8 |
| healthy-ssh-noise | ✅ | 100% | ✅ | 0 | ✅ | 218 | 62.4 |

**Valid:** 3/3  
**Critical OK:** 3/3  
**Mislabeled commands:** 1  
**Mean seconds per case:** 50.0
