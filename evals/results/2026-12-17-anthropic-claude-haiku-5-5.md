# Eval run: anthropic / claude-haiku-5-5 / 2026-12-17

| Case | Valid | Grounded | Critical OK | Mislabeled | Diag. first | Cause chars | Seconds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ext4-readonly | ✅ | 100% | ✅ | 0 | ✅ | 288 | 7.4 |
| disk-full | ✅ | 100% | ✅ | 0 | ✅ | 289 | 4.0 |
| healthy-ssh-noise | ❌ | 0% | ❌ | 0 | ❌ | 0 | 5.0 |

**Valid:** 2/3  
**Critical OK:** 2/3  
**Mislabeled commands:** 0  
**Mean seconds per case:** 5.5

## Failures

- `healthy-ssh-noise`: BackendError: Unusable response, stop_reason=max_tokens
