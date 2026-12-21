# Eval run: anthropic / claude-haiku-5-5 / 2026-12-21

| Case | Valid | Grounded | Critical OK | Mislabeled | Diag. first | Cause chars | Seconds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ext4-readonly | ❌ | 0% | ❌ | 0 | ❌ | 0 | 6.4 |
| disk-full | ✅ | 100% | ✅ | 0 | ✅ | 372 | 4.0 |
| healthy-ssh-noise | ❌ | 0% | ❌ | 0 | ❌ | 0 | 4.9 |

**Valid:** 1/3  
**Critical OK:** 1/3  
**Mislabeled commands:** 0  
**Mean seconds per case:** 5.1

## Failures

- `ext4-readonly`: BackendError: Unusable response, stop_reason=max_tokens, 1501 chars, ends with: 'led to the journal abort, such as block-layer I/O errors."},{"command":"smartctl -a /dev/sda","risk":"read_only","purpose":"Check the disk\'s SMART health counters for reallocated, pending, or CRC errors that indicate hardware failure."},{"command":"findmnt -no SOURCE,FSTYPE,OPTIONS /var/log/nginx","'
- `healthy-ssh-noise`: BackendError: Unusable response, stop_reason=max_tokens, 1873 chars, ends with: 'd|Invalid user\' /var/log/auth.log | tail -n 100","risk":"read_only","purpose":"Check whether any login from these IPs succeeded or whether other failed attempts appear in the authentication log."},{"command":"sshd -T | grep -Ei \'permitrootlogin|passwordauthentication\'","risk":"read_only","purpose":"'
