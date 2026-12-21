# Lessons learned

What broke while building log-diagnose, and what I would do differently.

## A valid JSON is not a correct answer

Qwen 2.5 3B once returned `"command": "read_only"` for every suggested command: it put the risk label where the shell command should be. The output passed the grammar, Pydantic and the safety net, because all three only checked the shape. I added a field description with an example and a validator that rejects risk labels used as commands. Its error message is written for the model, since it is sent back on retry.

## Constraints you strip from the schema disappear for the model

The Anthropic structured-outputs API does not accept string length limits, so they are removed from the schema sent to it. Haiku therefore never knew that `purpose` was meant to be short. Validation still catches violations, but only after the tokens are paid for.

## Truncation is a total failure, and JSON is token-hungry

Haiku failed the healthy-logs case with `stop_reason=max_tokens`. The cut happened after 1,500 to 1,900 characters for 1,024 tokens: structured JSON costs well under 2 characters per token, against about 4 for plain English. My first guess (string length limits) was wrong; only adding the truncated tail to the error message showed the real cause.

## Change one variable at a time

Prompt and token limit were both suspects. Changing them separately showed that the prompt fixed the healthy case while the ext4 case still needed 2,048 tokens. Changing both at once would have hidden that.

## Evals catch regressions you are not looking at

"Only report real problems" fixed the healthy-logs case, and broke the incidents: Qwen stopped marking a corrupted filesystem as critical (Critical OK 3/3 to 1/3). I would have shipped it if I had only rerun the case I was fixing. Defining each severity level explicitly fixed it.

## temperature 0 means same exact input, same output

Moving the sample log from a Python string to a file added one trailing newline, and Qwen's answer changed completely. Small models are very sensitive to irrelevant details, which is why a single example proves nothing.

## A clean install is the only proof that dependencies are declared

`typer` and `pydantic-settings` were installed in my virtualenv but never committed to `pyproject.toml`. Everything worked locally; `uv sync` on a fresh environment removed them and broke the build. That is exactly what CI on a fresh runner is for.

## An empty error message is a bug

`httpx.ReadTimeout` has an empty string representation, so the CLI printed `Error:` and nothing else. Errors now always include the exception type, and backend errors include the end of the truncated output.

## What I would do differently

- Start the eval harness on day one, with at least 20 cases, before touching the prompt.
- Record every setting that can change a result (prompt hash, model, token limit) from the first eval run.
- Run each case several times against non-deterministic models and report failure rates.
- List failing evidence lines and mislabeled commands in the report, not just their count.
