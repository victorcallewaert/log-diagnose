# Eval run: anthropic / claude-haiku-5-5 / 2026-12-21 11:11

- Provider: anthropic
- Model: claude-haiku-5-5
- Prompt: 22221f22
- Max tokens: 2048

| Case | Valid | Grounded | Critical OK | Mislabeled | Diag. first | Cause chars | Seconds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ext4-readonly | ✅ | 100% | ✅ | 1 | ✅ | 195 | 4.8 |
| disk-full | ✅ | 100% | ✅ | 0 | ✅ | 238 | 4.5 |
| healthy-ssh-noise | ✅ | 100% | ✅ | 0 | ✅ | 180 | 3.1 |

**Valid:** 3/3  
**Critical OK:** 3/3  
**Mislabeled commands:** 1  
**Mean seconds per case:** 4.1
