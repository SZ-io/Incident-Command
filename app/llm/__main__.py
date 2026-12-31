"""uv run python -m app.llm: one tiny real call, to check the key and the model by hand.

It costs money, a small part of a cent. No test and no CI job may run it.
"""

import asyncio
import os
import sys

from . import AIClient, AIError, load_settings

MESSAGES = [{"role": "user", "content": "Answer with the word ok in the field word."}]
SCHEMA = {
    "type": "object",
    "properties": {"word": {"type": "string"}},
    "required": ["word"],
    "additionalProperties": False,
}


async def check(client: AIClient) -> int:
    try:
        answer = await client.complete(MESSAGES, temperature=0.4, schema=SCHEMA)
    except AIError as error:
        print(f"Failed: {error.kind} (status {error.status}): {error}")
        return 1
    finally:
        await client.aclose()
    print(f"Model:  {answer.model}")
    print(f"Time:   {answer.seconds:.1f} s")
    print(f"Tokens: {answer.input_tokens} in, {answer.output_tokens} out")
    print(f"Cost:   ${answer.cost}")
    return 0


def main(make_client=AIClient) -> int:
    if "CI" in os.environ:
        print("This makes a real AI call, so it does not run in CI.")
        return 1
    settings = load_settings()
    if settings is None:
        print("OPENROUTER_API_KEY is missing or does not look like a key.")
        return 1
    return asyncio.run(check(make_client(settings)))


if __name__ == "__main__":
    sys.exit(main())
