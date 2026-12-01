"""
TOPIC: Threading > queue.Queue producer-consumer

SUMMARY: Producers put work into a BOUNDED queue.Queue(maxsize=N); consumers
         get() and process. When the queue is full, put() blocks the producer
         (backpressure). Stop consumers with one sentinel (None) per consumer.
         task_done() for every get(), q.join() waits until all processed.
         Handle per-job errors so a worker never dies and leaves the queue stuck.
KEY IDEA: Decouple production from consumption; bound the buffer.
KEYWORDS: producer consumer, queue.Queue, maxsize, backpressure, sentinel,
          poison pill, task_done, join, worker threads, threading, bounded buffer

LEVELS:
  L1 basic      - 1 producer, 2 consumers, sentinel shutdown
  L2 variant    - per-job error handling + results queue
  L3 production - graceful shutdown with threading.Event + get(timeout) polling
"""
import queue
import threading
import time


def level1() -> None:
    jobs: queue.Queue[str | None] = queue.Queue(maxsize=4)

    def worker() -> None:
        while True:
            job = jobs.get()
            try:
                if job is None:
                    return
                print(f"  {threading.current_thread().name} -> {job.upper()}")
            finally:
                jobs.task_done()

    threads = [threading.Thread(target=worker, name=f"w{i}") for i in range(2)]
    for t in threads:
        t.start()
    for doc in ["doc a", "doc b", "doc c"]:
        jobs.put(doc)                        # blocks when 4 items pending
    for _ in threads:
        jobs.put(None)                       # one poison pill per worker
    jobs.join()
    for t in threads:
        t.join()


def level2() -> list:
    jobs: queue.Queue = queue.Queue(maxsize=10)
    results: queue.Queue = queue.Queue()

    def worker() -> None:
        while (job := jobs.get()) is not None:
            try:
                if job % 4 == 0:
                    raise ValueError(f"job {job} failed")
                results.put(("ok", job * 10))
            except Exception as e:           # worker survives bad jobs
                results.put(("error", str(e)))
            finally:
                jobs.task_done()
        jobs.task_done()                     # for the sentinel

    ts = [threading.Thread(target=worker) for _ in range(3)]
    for t in ts:
        t.start()
    for i in range(1, 9):
        jobs.put(i)
    for _ in ts:
        jobs.put(None)
    for t in ts:
        t.join()
    return sorted(results.queue)


def level3() -> int:
    jobs: queue.Queue[int] = queue.Queue()
    stop = threading.Event()
    processed = [0]
    lock = threading.Lock()

    def worker() -> None:
        while not stop.is_set():
            try:
                job = jobs.get(timeout=0.05)  # wake up periodically to check stop
            except queue.Empty:
                continue
            with lock:
                processed[0] += 1
            jobs.task_done()

    ts = [threading.Thread(target=worker, daemon=True) for _ in range(2)]
    for t in ts:
        t.start()
    for i in range(20):
        jobs.put(i)
    jobs.join()                              # drain
    stop.set()                               # then signal shutdown
    for t in ts:
        t.join()
    return processed[0]


if __name__ == "__main__":
    level1()
    print("L2 results:", level2())
    print("L3 processed before graceful stop:", level3())
