"""
TOPIC: Generators > yield vs return, yield from, send, async generators
QUESTION: What is the difference between yield and return?

SUMMARY: return ENDS the function and sends back one value. yield turns the
         function into a GENERATOR: each next() runs until the next yield,
         SUSPENDS preserving local state, and resumes later. A generator is
         consumed once. `return x` inside a generator raises StopIteration(x).
KEY IDEA: Return ends; yield pauses and resumes.
KEYWORDS: yield, return, generator, iterator, next, StopIteration, lazy,
          yield from, send, generator expression, async generator

LEVELS:
  L1 basic      - return list vs yield values; generator consumed once
  L2 variant    - yield from, infinite generator + islice, generator expression
  L3 production - send() coroutine-style generator, async generator (async for)
"""
import asyncio
import itertools


# ---- L1 --------------------------------------------------------------------
def squares_list(n: int) -> list[int]:
    return [i * i for i in range(n)]          # builds everything now


def squares_gen(n: int):
    for i in range(n):
        print(f"    (computing {i})")
        yield i * i                            # pause here


# ---- L2 --------------------------------------------------------------------
def flatten(nested):
    for item in nested:
        if isinstance(item, list):
            yield from flatten(item)           # delegate to sub-generator
        else:
            yield item


def ids():
    n = 0
    while True:                                # infinite, still O(1) memory
        yield n
        n += 1


# ---- L3 --------------------------------------------------------------------
def running_average():
    total, count, avg = 0.0, 0, None
    while True:
        value = yield avg                      # receive via send()
        total += value
        count += 1
        avg = total / count


async def stream_tokens(text: str):            # async generator (LLM streaming!)
    for tok in text.split():
        await asyncio.sleep(0)
        yield tok


async def consume() -> list[str]:
    return [t async for t in stream_tokens("hello from the model")]


if __name__ == "__main__":
    print("L1 list:", squares_list(3))
    g = squares_gen(3)
    print("L1 next:", next(g))
    print("L1 rest:", list(g))
    print("L1 consumed again:", list(g))       # [] - generators are single-use

    print("L2 flatten:", list(flatten([1, [2, [3, 4]], 5])))
    print("L2 islice infinite:", list(itertools.islice(ids(), 5)))
    print("L2 genexpr sum:", sum(x * x for x in range(1_000_000)))

    avg = running_average()
    next(avg)                                  # prime the generator
    print("L3 send:", [avg.send(v) for v in (10, 20, 30)])
    print("L3 async gen:", asyncio.run(consume()))
