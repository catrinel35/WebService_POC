"""
Modul pentru colectarea metricilor de performanta.
"""
import time
import psutil
import os

def measure(func, *args, **kwargs):
    """
    Executa o functie si returneaza:
      - latenta (ms)
      - marimea payload-ului de raspuns (bytes)  -- opțional, setat din exterior
      - utilizarea CPU (%)
      - utilizarea memoriei (MB)
    """
    process = psutil.Process(os.getpid())

    # masurim memoria inainte
    mem_before = process.memory_info().rss / (1024 * 1024)  # MB

    # masurim CPU si latenta
    cpu_before = psutil.cpu_percent(interval=None)
    t_start    = time.perf_counter()

    result = func(*args, **kwargs)

    t_end   = time.perf_counter()
    cpu_after = psutil.cpu_percent(interval=None)

    mem_after = process.memory_info().rss / (1024 * 1024)

    latency_ms  = (t_end - t_start) * 1000
    cpu_usage   = (cpu_before + cpu_after) / 2
    mem_delta   = mem_after - mem_before

    return {
        "result":     result,
        "latency_ms": round(latency_ms, 3),
        "cpu_pct":    round(cpu_usage, 2),
        "mem_mb":     round(mem_delta, 4),
    }
