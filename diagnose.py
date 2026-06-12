"""
Ruleaza acest script cu serverele pornite pentru a diagnostica delay-ul.
python diagnose.py
"""
import socket
import time
import http.client
import requests

print("=== Test 1: TCP connect raw ===")
t = time.perf_counter()
s = socket.create_connection(("localhost", 8003), timeout=10)
print(f"TCP connect: {(time.perf_counter()-t)*1000:.1f}ms")
s.close()

print("\n=== Test 2: HTTP raw (fara requests) ===")
t = time.perf_counter()
conn = http.client.HTTPConnection("localhost", 8003, timeout=10)
conn.request("GET", "/add?a=1&b=1")
r = conn.getresponse()
body = r.read()
conn.close()
print(f"HTTP raw: {(time.perf_counter()-t)*1000:.1f}ms -> {body}")

print("\n=== Test 3: HTTP raw cu conexiune reutilizata ===")
conn = http.client.HTTPConnection("localhost", 8003, timeout=10)
for i in range(3):
    t = time.perf_counter()
    conn.request("GET", "/add?a=1&b=1")
    r = conn.getresponse()
    body = r.read()
    print(f"  Request {i+1}: {(time.perf_counter()-t)*1000:.1f}ms")
conn.close()

print("\n=== Test 4: requests cu Session (keep-alive) ===")
session = requests.Session()
for i in range(3):
    t = time.perf_counter()
    r = session.get("http://localhost:8003/add?a=1&b=1")
    print(f"  Request {i+1}: {(time.perf_counter()-t)*1000:.1f}ms -> {r.json()}")
session.close()

print("\n=== Test 5: requests normal (fara session) ===")
for i in range(3):
    t = time.perf_counter()
    r = requests.get("http://localhost:8003/add?a=1&b=1")
    print(f"  Request {i+1}: {(time.perf_counter()-t)*1000:.1f}ms")