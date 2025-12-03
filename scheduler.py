# scheduler.py - simple priority and time-based cooperative scheduler for simulation
import time
import heapq

class PeriodicTask:
    def __init__(self, name, period_s, priority, func):
        self.name = name
        self.period = period_s
        self.priority = priority
        self.func = func
        self.next_time = time.monotonic() + self.period

    def run_once(self):
        self.func()
        self.next_time += self.period

    def __lt__(self, other):
        # heapq sorts by next_time then priority
        if self.next_time == other.next_time:
            return self.priority < other.priority
        return self.next_time < other.next_time

class Scheduler:
    def __init__(self):
        self.tasks = []

    def add_task(self, task: PeriodicTask):
        heapq.heappush(self.tasks, task)

    def run_forever(self):
        try:
            while True:
                now = time.monotonic()
                if not self.tasks:
                    time.sleep(0.01)
                    continue
                task = self.tasks[0]  # peek
                if task.next_time <= now:
                    heapq.heappop(self.tasks)
                    task.run_once()
                    heapq.heappush(self.tasks, task)
                else:
                    # sleep a tiny bit until next task
                    to_sleep = max(0.0, min(0.001, task.next_time - now))
                    time.sleep(to_sleep)
        except KeyboardInterrupt:
            print("Scheduler stopped by user")
