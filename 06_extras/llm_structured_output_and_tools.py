"""
EXTRA - LLM structured output, tool calling & validation loop (stdlib-first)

ANSWER: Ask the model for JSON matching a schema; VALIDATE it at the boundary
        (Pydantic in real code, manual here), and on failure RETRY with the
        validation error fed back (repair loop, bounded attempts). Tool
        calling = model returns {"tool": name, "args": {...}}; dispatch via a
        registry of functions, validate args, run, feed result back.
HOOK:   Never trust LLM output: parse, validate, bound the retries.
KEYWORDS: structured output, JSON mode, tool calling, function calling, agent loop,
          validation, repair loop, json.loads, JSONDecodeError, Pydantic,
          tool registry, ReAct

LEVELS:
  L1 basic      - parse + validate JSON output, raise on invalid
  L2 variant    - repair loop: re-prompt with the error (bounded)
  L3 production - tiny agent loop: tool registry, arg validation, max steps
"""
import json
from collections.abc import Callable

SCHEMA = {"sentiment": str, "score": float}


class InvalidOutput(ValueError):
    pass


# ---- L1 --------------------------------------------------------------------
def parse_output(raw: str) -> dict:
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise InvalidOutput(f"not JSON: {e}") from None
    for key, typ in SCHEMA.items():
        if key not in data:
            raise InvalidOutput(f"missing field {key!r}")
        if not isinstance(data[key], typ):
            raise InvalidOutput(f"{key!r} must be {typ.__name__}")
    if not 0 <= data["score"] <= 1:
        raise InvalidOutput("score must be in [0, 1]")
    return data


# ---- L2 --------------------------------------------------------------------
class ScriptedLLM:
    """Fake model returning pre-scripted answers in order."""

    def __init__(self, answers: list[str]) -> None:
        self.answers, self.prompts = list(answers), []

    def generate(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.answers.pop(0)


def structured_call(llm, prompt: str, attempts: int = 3) -> dict:
    current = prompt
    for _ in range(attempts):
        raw = llm.generate(current)
        try:
            return parse_output(raw)
        except InvalidOutput as e:
            current = f"{prompt}\nYour previous answer was invalid ({e}). Return ONLY valid JSON."
    raise InvalidOutput(f"no valid output after {attempts} attempts")


# ---- L3 --------------------------------------------------------------------
TOOLS: dict[str, Callable[..., str]] = {}


def tool(fn):
    TOOLS[fn.__name__] = fn
    return fn


@tool
def get_weather(city: str) -> str:
    return f"18C and sunny in {city}"


@tool
def add(a: float, b: float) -> str:
    return str(a + b)


def run_agent(llm, question: str, max_steps: int = 5) -> str:
    transcript = [f"user: {question}"]
    for _ in range(max_steps):
        msg = json.loads(llm.generate("\n".join(transcript)))
        if "final" in msg:
            return msg["final"]
        name, args = msg["tool"], msg.get("args", {})
        if name not in TOOLS:
            transcript.append(f"tool_error: unknown tool {name}")
            continue
        try:
            result = TOOLS[name](**args)
        except TypeError as e:                           # bad arguments
            result = f"tool_error: {e}"
        transcript.append(f"tool[{name}]: {result}")
    return "stopped: max steps reached"


if __name__ == "__main__":
    print("L1:", parse_output('{"sentiment": "positive", "score": 0.9}'))
    llm = ScriptedLLM(["Sure! here it is", '{"sentiment": "neg", "score": 7.0}',
                       '{"sentiment": "negative", "score": 0.7}'])
    result = structured_call(llm, "Classify: I hate it")
    print("L2 repaired after", len(llm.prompts), "tries:", result)
    agent_llm = ScriptedLLM([
        '{"tool": "get_weather", "args": {"city": "Rome"}}',
        '{"tool": "add", "args": {"a": 2, "b": 3}}',
        '{"final": "It is sunny in Rome and 2+3=5"}',
    ])
    print("L3 agent:", run_agent(agent_llm, "Weather in Rome and 2+3?"))
    print("   transcript seen by model at last step:\n   " + agent_llm.prompts[-1].replace("\n", "\n   "))
