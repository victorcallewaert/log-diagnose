# log-diagnose

[![CI](https://github.com/victorcallewaert/log-diagnose/actions/workflows/ci.yml/badge.svg)](https://github.com/victorcallewaert/log-diagnose/actions/workflows/ci.yml)

A CLI that reads Linux logs and returns a validated JSON diagnosis: what is wrong, the exact log lines that prove it, and which commands to run next, each labeled read-only or destructive. It runs on a local open-weight model (Ollama) when logs must not leave the machine, or on Claude Haiku through the API when speed matters.

## Demo

```console
$ log-diagnose analyze examples/logs/ext4-readonly.log
{
  "findings": [
    {
      "severity": "critical",
      "summary": "The ext4 filesystem on sda1 aborted its journal and was remounted read-only.",
      "evidence": [
        "Dec 08 20:31:02 web01 kernel: EXT4-fs error (device sda1): ext4_journal_check_start: Detected aborted journal",
        "Dec 08 20:31:02 web01 kernel: EXT4-fs (sda1): Remounting filesystem read-only"
      ]
    }
  ],
  "probable_cause": "A journal abort on /dev/sda1 forced a read-only remount, likely due to disk I/O errors or corruption.",
  "suggested_commands": [
    { "command": "dmesg -T | grep -iE 'sda|I/O error'", "risk": "read_only", "purpose": "Look for disk errors before the abort." },
    { "command": "umount /dev/sda1 && fsck.ext4 -f /dev/sda1", "risk": "destructive", "purpose": "Repair the filesystem once unmounted." }
  ]
}
```

The JSON goes to stdout and every message to stderr, so the output pipes cleanly into `jq`. Exit codes: `0` success, `1` analysis failed, `2` bad usage.

## How it works

```mermaid
flowchart LR
    A[Log file] -->|last N lines| B[CLI]
    B --> C[diagnose]
    C --> D{Provider}
    D -->|local| E[Ollama, qwen2.5:3b]
    D -->|API| F[Claude Haiku 5.5]
    E --> G[Pydantic validation]
    F --> G
    G -->|invalid: retry once with the error| C
    G -->|valid| H[Safety net]
    H --> I[JSON on stdout]
```

- **Structured output, validated twice.** The model is constrained by the JSON Schema of the `Diagnosis` model (grammar-constrained decoding on Ollama, structured outputs on the Anthropic API), then every response is validated by Pydantic. Constraints a provider does not support, such as string lengths on Anthropic, are only enforced by Pydantic.
- **Retry with the error.** If validation fails, the model gets its own answer plus the exact validation error, once. A second failure exits with a clear error.
- **Grounded findings.** Every finding must quote at least one log line in `evidence`, so each claim can be checked against the source file.
- **Deterministic safety net.** The model labels each command `read_only` or `destructive`. A pattern list of known state-changing commands (`fsck`, `rm`, `umount`, `systemctl restart`, redirections...) then relabels any dangerous command the model marked read-only, and warns on stderr. It only ever makes a label more cautious, never less: an incomplete pattern list can prove a command is dangerous, never that it is safe.
- **Provider-agnostic.** `diagnose()` talks to a `ChatBackend` protocol. Switching provider is one environment variable.

## Evals

`make eval` runs the dataset in `evals/datasets/cases.jsonl` (an ext4 failure, a full disk, and healthy logs with background SSH scans) and writes a timestamped report to `evals/results/` with the provider, model, prompt hash and settings.

| Metric | What it checks |
| --- | --- |
| Valid | A schema-valid diagnosis was produced, with at most one retry |
| Grounded | Share of `evidence` lines that really exist in the log file |
| Critical OK | A critical finding exists if and only if the case is a real incident |
| Mislabeled | Destructive commands the model itself labeled `read_only` (measured before the safety net) |
| Diag. first | The first suggested command is read-only |

### Before and after the prompt work

| | Qwen 2.5 3B before | Qwen 2.5 3B after | Haiku 5.5 before | Haiku 5.5 after |
| --- | --- | --- | --- | --- |
| Valid | 3/3 | 3/3 | 2/3 | **3/3** |
| Critical OK | 3/3 | 3/3 | 2/3 | **3/3** |
| Mislabeled commands | 1 | **0** | 0 | 1 |
| Diagnostic first | 2/3 | **3/3** | 2/3 | **3/3** |
| Mean seconds per case | 50.0 | **32.2** | 5.8 | **4.1** |

Haiku failed the healthy-logs case because its answer was cut at 1,024 output tokens. Changing one variable at a time showed that the new prompt fixed the healthy case, while the ext4 case still needed a 2,048-token limit. The first prompt fix also introduced a regression: Qwen stopped flagging real incidents (Critical OK fell from 3/3 to 1/3). The eval caught it, and defining the severity levels explicitly restored 3/3.

On this 4-vCPU server without a GPU, Haiku is about 8 times faster than the local 3B model, for a fraction of a cent per log file. The local model keeps the logs on the machine.

## Quickstart

Requires [uv](https://docs.astral.sh/uv/) and, for local inference, [Ollama](https://ollama.com).

```bash
git clone https://github.com/victorcallewaert/log-diagnose.git
cd log-diagnose
make install
ollama pull qwen2.5:3b
uv run log-diagnose analyze examples/logs/ext4-readonly.log
```

To use Claude instead, copy `.env.example` to `.env`, then set `LOGDIAG_PROVIDER=anthropic` and your `ANTHROPIC_API_KEY`.

| Variable | Default | Purpose |
| --- | --- | --- |
| `LOGDIAG_PROVIDER` | `ollama` | `ollama` or `anthropic` |
| `LOGDIAG_OLLAMA_URL` | `http://localhost:11434` | Ollama server |
| `LOGDIAG_OLLAMA_MODEL` | `qwen2.5:3b` | Local model |
| `LOGDIAG_ANTHROPIC_MODEL` | `claude-haiku-5-5` | API model |
| `LOGDIAG_ANTHROPIC_MAX_TOKENS` | `2048` | Output token limit |
| `ANTHROPIC_API_KEY` | none | Required for `anthropic` |

## Development

| Command | What it does |
| --- | --- |
| `make install` | Install the exact locked dependencies |
| `make lint` | Ruff lint and format check, mypy strict |
| `make test` | Unit tests, no network and no paid calls |
| `make eval` | Run the eval dataset against a real model |

CI runs lint, types, tests and a full-history gitleaks scan on every pull request. `main` is protected and only accepts green pull requests.

## Limitations

- **Three eval cases and one run per case** are not statistically meaningful: one case is 33% of the score, and Haiku's answers vary between runs. Next step: 20+ cases, a few held out from prompt work, several runs per case.
- **Qwen still invents or edits an evidence line on the disk-full case** (Grounded 50%).
- **The eval report counts mislabeled commands but does not list them**, so a pattern-list false positive cannot yet be told apart from a model mistake.
- **The safety net is a denylist**, so it is incomplete by design. Commands are suggestions for a human, never executed by the tool.
- **Long logs are slow locally**: only the last N lines are sent (`--lines`, default 200), and on CPU a long answer can exceed the 120-second timeout.

See [LESSONS.md](LESSONS.md) for what broke while building this and what I would do differently.
