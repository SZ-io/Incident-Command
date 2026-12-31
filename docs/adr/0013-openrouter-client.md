# 0013: The OpenRouter client

**Context:** live turns (#23) and the AI debrief (#25) need an AI model. The key costs money if it leaks, one model costs up to ten times more at some providers, and an AI service can fail in many ways. Some failures pass, and others stay until somebody changes the key or the setting.

**Decision:** one small async client in `app/llm/client.py`, with httpx and no SDK.
- **Settings:** `OPENROUTER_API_KEY`, and `OPENROUTER_MODEL` with the default `deepseek/deepseek-v4.1-flash`. A key that is missing or has the wrong form gives one warning without the key, and no live mode. #27 compares the models.
- **Limits of a call:** 20 seconds in all, 2,000 output tokens, 1 MB of answer, and only providers that ask for at most $0.30 for a million input tokens and $1.20 for a million output tokens.
- **Errors:** eleven kinds, each with a fixed text and `can_retry`. The key, the credit, an unsuitable request and a refusal by the service can't be fixed by a retry. The client itself never retries.
- **Key and prompt:** an `AIError` holds only fixed texts and numbers. An httpx error holds the request and so the key, and Python attaches it to any error raised in its `except` block. So the client returns its own error from that block and raises it later, after it has dropped the prompt and the answer. The logs of httpx and httpcore start at WARNING, because httpcore writes headers at DEBUG. Redirects and proxies from the environment are not used.
- **Log:** one line for each finished call, with the model, seconds, tokens and cost, or the kind of error and the status.
- **Real calls:** only `uv run python -m app.llm`, by hand. It refuses to run if `CI` is set. Tests have no key, and a guard in `tests/conftest.py` fails each test that opens a connection from Python.

**Alternatives:**
- The SDK of OpenAI or OpenRouter: one more package, with its own retries, and errors that hold the request.
- Streaming the turn to the player: it can be shown only after the validator has seen all of it.
- No price limit: the cost of a run would depend on which provider is free.

**Consequences:**
- If every provider within the price limit is down, the call fails. A more expensive model needs another limit in the code.
- A cancelled or stopped call may still cost money, and the log can't show how much.
- The spend cap of $5 is set on the key at OpenRouter, not in the code.
- The first real calls, on 2026-12-31, all worked: one test call and 14 calls for turns, with the default model. A turn took 3.1 seconds and cost $0.0004 on average, from $0.0002 to $0.0007. Of the 25 calls in the next three runs, 21 finished, in 3.0 seconds and for $0.0008 on average, and 4 were cancelled by the game. No real error has been seen yet, so the error table still comes only from OpenRouter's documentation.
