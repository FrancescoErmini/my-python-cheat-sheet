# Threading: the basics

Start here. Once this is clear, move on to [`00_recipes_threading.py`](00_recipes_threading.py).

Two skeletons: **A. several threads working together** (the simplest) and
**B. producer / consumer with a queue** (the most common pattern).

---

## A. Several threads working together

### 1. The idea: supermarket checkouts

- You have 10 customers. With **one checkout** you serve them one after another.
- Open **4 checkouts** (4 threads): customers are served in parallel and you finish sooner.
- The checkouts share **one ledger of totals**: if two cashiers write to it at the same instant, one overwrites the other. So the ledger has **a key** (the `Lock`): only whoever holds the key may write.

This works well when the work is mostly **waiting** (network, disk): while one thread waits, the others work.

### 2. The operations

```python
from concurrent.futures import ThreadPoolExecutor
import threading

with ThreadPoolExecutor(max_workers=4) as pool:      # open 4 "checkouts"
    results = list(pool.map(function, items))        # function(x) for every x, in parallel

lock = threading.Lock()
with lock:            # only one thread at a time gets in here
    total += 1
```

### 3. The skeleton, always the same

```python
import threading
import time
from concurrent.futures import ThreadPoolExecutor

total = 0
lock = threading.Lock()


def work(x):
    global total
    time.sleep(0.1)            # <-- the real work goes here (e.g. download(x))
    with lock:                 # protect shared state
        total += 1
    return x * 2


start = time.perf_counter()
with ThreadPoolExecutor(max_workers=4) as pool:
    results = list(pool.map(work, range(10)))     # same order as the input

print(results)                                     # [0, 2, 4, ..., 18]
print(total)                                       # 10
print(f"{time.perf_counter() - start:.1f}s")      # ~0.3s instead of 1s
```

### 4. What happens, step by step

1. `ThreadPoolExecutor(4)` creates 4 threads ready to work.
2. `pool.map` hands each thread one item; when a thread finishes, it takes the next one.
3. While one thread sleeps (`sleep` = waiting on the network), the others work: 10 jobs of 0.1s in ~0.3s.
4. When two threads want to update `total`, the `Lock` makes them take turns.
5. Leaving the `with` block, the main thread waits for every worker to finish.

### The 3 questions that usually cause confusion

**"Why do I need a lock if there is a GIL?"** `total += 1` is three steps (read, add, write). A thread can be interrupted in the middle and an increment is lost. The GIL does not prevent that.

**"What if one call fails?"** With `map` the exception surfaces while you iterate the results and you lose the rest. If failures are possible, use `submit` + `as_completed` (see the recipes).

**"Threads or processes?"** Threads for **waiting** work (network, disk). For heavy **computation** threads do not speed things up (GIL): use processes (folder `02_multiprocessing`).

---

## B. Producer / consumer with a queue

### 1. The idea: a pizzeria

- The **waiter** (producer) takes orders and pins them on a hook.
- The **hook** (the queue) is a line of orders: first in, first served.
- The **pizza makers** (consumers, 3 threads) each take the next order from the hook, make the pizza, then take another one.
- If the hook is empty, a pizza maker **waits** doing nothing.
- At closing time the waiter pins one **"CLOSED" note per pizza maker**. Whoever reads it takes off the apron and goes home. That note is the **sentinel**.

The producer doesn't know who will do the work and the consumers don't know where it comes from: they only talk through the queue.

### 2. The 3 queue operations

```python
from queue import Queue

q = Queue()
q.put(x)      # append x to the end of the queue
x = q.get()   # take the first item; if the queue is empty, WAIT until something arrives
```

`Queue` is already thread-safe: many threads can `put` and `get` at the same time without a lock. That is why it is used.

### 3. The skeleton, always the same

```python
import threading
from queue import Queue

STOP = None          # the sentinel: a value that can never be real data
N_WORKERS = 3

q = Queue()
results = []
lock = threading.Lock()


# ---- PRODUCER: fill the queue, then one sentinel per worker
def producer():
    for i in range(1, 21):
        q.put(i)
    for _ in range(N_WORKERS):
        q.put(STOP)


# ---- CONSUMER: infinite loop, exits when it sees the sentinel
def consumer():
    while True:
        item = q.get()             # waits here if the queue is empty
        if item is STOP:
            break                  # this worker is done
        r = f"processed-{item}"    # <-- the real work goes here (e.g. download(item))
        with lock:
            results.append(r)


# ---- MAIN: create the threads, start them, wait for them
threads = [threading.Thread(target=producer)]
threads += [threading.Thread(target=consumer) for _ in range(N_WORKERS)]

for t in threads:
    t.start()      # all of them start
for t in threads:
    t.join()       # main waits for each one to finish

print(len(results))   # 20
```

There are always three parts: **producer**, **consumer** and a **main** that starts and waits. Only what you put in the queue and what the consumer does with each item change.

### 4. What happens, step by step

1. Main starts 4 threads: 1 producer and 3 consumers.
2. The consumers call `q.get()` but the queue is empty, so they wait.
3. The producer puts 1, 2, 3, ... and each free consumer takes the next item and processes it.
4. The producer runs out of numbers and puts STOP, STOP, STOP, one per consumer.
5. Each consumer that gets STOP leaves the `while` loop and its thread ends.
6. Main was blocked on `join()`: when every thread is done, it continues and prints.

### The 3 questions that usually cause confusion

**"Why one sentinel per worker?"** Each `get` takes one item. With a single STOP, one worker exits and the other two stay blocked on `get()` forever, so the program never ends.

**"How do I pass data?"** With `put` from the producer and `get` from the consumer, nothing else. You don't pass arguments to the thread functions: both see the same queue.

**"How do I return results?"** A `Thread` has no return value. Either write to a shared list protected by a lock, as above, or put results in a second `Queue`, which is already thread-safe.
