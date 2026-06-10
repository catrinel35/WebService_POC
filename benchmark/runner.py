"""
Benchmark Runner - testeaza toate protocoalele si salveaza rezultatele.

Rulare:
    python benchmark/runner.py

Asigura-te ca toate serverele sunt pornite inainte!
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import xmlrpc.client
import requests
import json
import csv
from benchmark.metrics import measure

# ─── Configurare ──────────────────────────────────────────────
N_REQUESTS   = 100
RESULTS_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "results", "results.csv")

# ─── Client SOAP (requests + XML pur, fara zeep) ──────────────

def soap_call(operation, params_xml):
    """Trimite un request SOAP manual."""
    body = f"""<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/">
  <soapenv:Body>
    <{operation}>
      {params_xml}
    </{operation}>
  </soapenv:Body>
</soapenv:Envelope>"""
    r = requests.post(
        "http://localhost:8002/",
        data=body.encode("utf-8"),
        headers={"Content-Type": "text/xml", "SOAPAction": operation},
    )
    return r.text

# ─── Functii de apel ──────────────────────────────────────────

xmlrpc_client = None

def get_xmlrpc_client():
    global xmlrpc_client
    if xmlrpc_client is None:
        xmlrpc_client = xmlrpc.client.ServerProxy("http://localhost:8001/")
    return xmlrpc_client

# ADD
def call_xmlrpc_add():
    return get_xmlrpc_client().add(5, 3)

def call_soap_add():
    return soap_call("add", "<a>5</a><b>3</b>")

def call_rest_add():
    r = requests.get("http://localhost:8003/add", params={"a": 5, "b": 3})
    return r.json()["result"]

def call_graphql_add():
    r = requests.post("http://localhost:8004/graphql", json={"query": "{ add(a: 5, b: 3) }"})
    return r.json()["data"]["add"]

# PRODUCTS
def call_xmlrpc_products():
    return json.loads(get_xmlrpc_client().get_products())

def call_soap_products():
    return soap_call("get_products", "")

def call_rest_products():
    r = requests.get("http://localhost:8003/products")
    return r.json()

def call_graphql_products():
    r = requests.post("http://localhost:8004/graphql",
                      json={"query": "{ products { id name price } }"})
    return r.json()["data"]["products"]

# ECHO
def call_xmlrpc_echo():
    return get_xmlrpc_client().echo("hello")

def call_soap_echo():
    return soap_call("echo", "<message>hello</message>")

def call_rest_echo():
    r = requests.post("http://localhost:8003/echo", json={"message": "hello"})
    return r.json()["result"]

def call_graphql_echo():
    r = requests.post("http://localhost:8004/graphql",
                      json={"query": '{ echo(message: "hello") }'})
    return r.json()["data"]["echo"]

# ─── Runner ───────────────────────────────────────────────────

def run_test(name, func):
    print(f"  Testez {name} ({N_REQUESTS} request-uri)...", end=" ", flush=True)
    rows = []
    for i in range(N_REQUESTS):
        try:
            m = measure(func)
            rows.append({
                "protocol":  name,
                "iteration": i + 1,
                "latency_ms": m["latency_ms"],
                "cpu_pct":    m["cpu_pct"],
                "mem_mb":     m["mem_mb"],
            })
        except Exception as e:
            print(f"\n    EROARE la iteratia {i+1}: {e}")
    if rows:
        avg_lat = sum(r["latency_ms"] for r in rows) / len(rows)
        print(f"done  (avg latency: {avg_lat:.2f} ms)")
    return rows

def check_servers():
    checks = [
        ("XML-RPC (8001)", lambda: requests.get("http://localhost:8001/", timeout=2)),
        ("SOAP    (8002)", lambda: requests.get("http://localhost:8002/", timeout=2)),
        ("REST    (8003)", lambda: requests.get("http://localhost:8003/add?a=1&b=1", timeout=2)),
        ("GraphQL (8004)", lambda: requests.post("http://localhost:8004/graphql",
                           json={"query": "{add(a:1,b:1)}"}, timeout=2)),
    ]
    all_ok = True
    for name, fn in checks:
        try:
            fn()
            print(f"  ✓ {name} - OK")
        except Exception:
            print(f"  ✗ {name} - NU RASPUNDE! Porneste serverul.")
            all_ok = False
    return all_ok

def save_results(all_rows):
    os.makedirs(os.path.dirname(RESULTS_FILE), exist_ok=True)
    with open(RESULTS_FILE, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["protocol","iteration","latency_ms","cpu_pct","mem_mb"])
        writer.writeheader()
        writer.writerows(all_rows)
    print(f"\nRezultate salvate in: {RESULTS_FILE}")

def print_summary(all_rows):
    from collections import defaultdict
    grouped = defaultdict(list)
    for r in all_rows:
        grouped[r["protocol"]].append(r["latency_ms"])
    print("\n" + "="*55)
    print(f"{'Protocol':<20} {'Avg (ms)':>10} {'Min (ms)':>10} {'Max (ms)':>10}")
    print("="*55)
    for proto, lats in sorted(grouped.items()):
        print(f"{proto:<20} {sum(lats)/len(lats):>10.2f} {min(lats):>10.2f} {max(lats):>10.2f}")
    print("="*55)

def main():
    print("\n╔══════════════════════════════════════╗")
    print("║  Web Service PoC - Benchmark Runner  ║")
    print("╚══════════════════════════════════════╝\n")

    print("Verificare servere...")
    if not check_servers():
        print("\nOpreste benchmark-ul. Porneste mai intai serverele.")
        return

    all_rows = []

    print("\n[Test 1/3] Operatie simpla: ADD(5, 3)")
    all_rows += run_test("XMLRPC_add",  call_xmlrpc_add)
    all_rows += run_test("SOAP_add",    call_soap_add)
    all_rows += run_test("REST_add",    call_rest_add)
    all_rows += run_test("GraphQL_add", call_graphql_add)

    print("\n[Test 2/3] Date complexe: GET_PRODUCTS (20 items)")
    all_rows += run_test("XMLRPC_products",  call_xmlrpc_products)
    all_rows += run_test("SOAP_products",    call_soap_products)
    all_rows += run_test("REST_products",    call_rest_products)
    all_rows += run_test("GraphQL_products", call_graphql_products)

    print("\n[Test 3/3] String echo")
    all_rows += run_test("XMLRPC_echo",  call_xmlrpc_echo)
    all_rows += run_test("SOAP_echo",    call_soap_echo)
    all_rows += run_test("REST_echo",    call_rest_echo)
    all_rows += run_test("GraphQL_echo", call_graphql_echo)

    save_results(all_rows)
    print_summary(all_rows)
    print("\nRuleaza 'python benchmark/plot_results.py' pentru grafice.")

if __name__ == "__main__":
    main()
"""
Benchmark Runner - testeaza toate protocoalele si salveaza rezultatele.

Rulare:
    python benchmark/runner.py

Asigura-te ca toate serverele sunt pornite inainte!
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import xmlrpc.client
import requests
import json
import csv
from benchmark.metrics import measure

# ─── Configurare ──────────────────────────────────────────────
N_REQUESTS   = 100
RESULTS_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "results", "results.csv")

# ─── Client SOAP (requests + XML pur, fara zeep) ──────────────

def soap_call(operation, params_xml):
    """Trimite un request SOAP manual."""
    body = f"""<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/">
  <soapenv:Body>
    <{operation}>
      {params_xml}
    </{operation}>
  </soapenv:Body>
</soapenv:Envelope>"""
    r = requests.post(
        "http://localhost:8002/",
        data=body.encode("utf-8"),
        headers={"Content-Type": "text/xml", "SOAPAction": operation},
    )
    return r.text

# ─── Functii de apel ──────────────────────────────────────────

xmlrpc_client = None

def get_xmlrpc_client():
    global xmlrpc_client
    if xmlrpc_client is None:
        xmlrpc_client = xmlrpc.client.ServerProxy("http://localhost:8001/")
    return xmlrpc_client

# ADD
def call_xmlrpc_add():
    return get_xmlrpc_client().add(5, 3)

def call_soap_add():
    return soap_call("add", "<a>5</a><b>3</b>")

def call_rest_add():
    r = requests.get("http://localhost:8003/add", params={"a": 5, "b": 3})
    return r.json()["result"]

def call_graphql_add():
    r = requests.post("http://localhost:8004/graphql", json={"query": "{ add(a: 5, b: 3) }"})
    return r.json()["data"]["add"]

# PRODUCTS
def call_xmlrpc_products():
    return json.loads(get_xmlrpc_client().get_products())

def call_soap_products():
    return soap_call("get_products", "")

def call_rest_products():
    r = requests.get("http://localhost:8003/products")
    return r.json()

def call_graphql_products():
    r = requests.post("http://localhost:8004/graphql",
                      json={"query": "{ products { id name price } }"})
    return r.json()["data"]["products"]

# ECHO
def call_xmlrpc_echo():
    return get_xmlrpc_client().echo("hello")

def call_soap_echo():
    return soap_call("echo", "<message>hello</message>")

def call_rest_echo():
    r = requests.post("http://localhost:8003/echo", json={"message": "hello"})
    return r.json()["result"]

def call_graphql_echo():
    r = requests.post("http://localhost:8004/graphql",
                      json={"query": '{ echo(message: "hello") }'})
    return r.json()["data"]["echo"]

# ─── Runner ───────────────────────────────────────────────────

def run_test(name, func):
    print(f"  Testez {name} ({N_REQUESTS} request-uri)...", end=" ", flush=True)
    rows = []
    for i in range(N_REQUESTS):
        try:
            m = measure(func)
            rows.append({
                "protocol":  name,
                "iteration": i + 1,
                "latency_ms": m["latency_ms"],
                "cpu_pct":    m["cpu_pct"],
                "mem_mb":     m["mem_mb"],
            })
        except Exception as e:
            print(f"\n    EROARE la iteratia {i+1}: {e}")
    if rows:
        avg_lat = sum(r["latency_ms"] for r in rows) / len(rows)
        print(f"done  (avg latency: {avg_lat:.2f} ms)")
    return rows

def check_servers():
    checks = [
        ("XML-RPC (8001)", lambda: requests.get("http://localhost:8001/", timeout=2)),
        ("SOAP    (8002)", lambda: requests.get("http://localhost:8002/", timeout=2)),
        ("REST    (8003)", lambda: requests.get("http://localhost:8003/add?a=1&b=1", timeout=2)),
        ("GraphQL (8004)", lambda: requests.post("http://localhost:8004/graphql",
                           json={"query": "{add(a:1,b:1)}"}, timeout=2)),
    ]
    all_ok = True
    for name, fn in checks:
        try:
            fn()
            print(f"  ✓ {name} - OK")
        except Exception:
            print(f"  ✗ {name} - NU RASPUNDE! Porneste serverul.")
            all_ok = False
    return all_ok

def save_results(all_rows):
    os.makedirs(os.path.dirname(RESULTS_FILE), exist_ok=True)
    with open(RESULTS_FILE, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["protocol","iteration","latency_ms","cpu_pct","mem_mb"])
        writer.writeheader()
        writer.writerows(all_rows)
    print(f"\nRezultate salvate in: {RESULTS_FILE}")

def print_summary(all_rows):
    from collections import defaultdict
    grouped = defaultdict(list)
    for r in all_rows:
        grouped[r["protocol"]].append(r["latency_ms"])
    print("\n" + "="*55)
    print(f"{'Protocol':<20} {'Avg (ms)':>10} {'Min (ms)':>10} {'Max (ms)':>10}")
    print("="*55)
    for proto, lats in sorted(grouped.items()):
        print(f"{proto:<20} {sum(lats)/len(lats):>10.2f} {min(lats):>10.2f} {max(lats):>10.2f}")
    print("="*55)

def main():
    print("\n╔══════════════════════════════════════╗")
    print("║  Web Service PoC - Benchmark Runner  ║")
    print("╚══════════════════════════════════════╝\n")

    print("Verificare servere...")
    if not check_servers():
        print("\nOpreste benchmark-ul. Porneste mai intai serverele.")
        return

    all_rows = []

    print("\n[Test 1/3] Operatie simpla: ADD(5, 3)")
    all_rows += run_test("XMLRPC_add",  call_xmlrpc_add)
    all_rows += run_test("SOAP_add",    call_soap_add)
    all_rows += run_test("REST_add",    call_rest_add)
    all_rows += run_test("GraphQL_add", call_graphql_add)

    print("\n[Test 2/3] Date complexe: GET_PRODUCTS (20 items)")
    all_rows += run_test("XMLRPC_products",  call_xmlrpc_products)
    all_rows += run_test("SOAP_products",    call_soap_products)
    all_rows += run_test("REST_products",    call_rest_products)
    all_rows += run_test("GraphQL_products", call_graphql_products)

    print("\n[Test 3/3] String echo")
    all_rows += run_test("XMLRPC_echo",  call_xmlrpc_echo)
    all_rows += run_test("SOAP_echo",    call_soap_echo)
    all_rows += run_test("REST_echo",    call_rest_echo)
    all_rows += run_test("GraphQL_echo", call_graphql_echo)

    save_results(all_rows)
    print_summary(all_rows)
    print("\nRuleaza 'python benchmark/plot_results.py' pentru grafice.")

if __name__ == "__main__":
    main()
