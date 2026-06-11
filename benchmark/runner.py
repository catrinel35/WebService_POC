"""
Benchmark Runner - testeaza toate protocoalele si salveaza rezultatele.
Rulare: python benchmark/runner.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import xmlrpc.client
import requests
import json, csv
from benchmark.metrics import measure

N_REQUESTS   = 100
RESULTS_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "results", "results.csv")

# ─── Client XML-RPC ───────────────────────────────────────────

_xmlrpc_client = None

def get_xmlrpc_client():
    global _xmlrpc_client
    if _xmlrpc_client is None:
        _xmlrpc_client = xmlrpc.client.ServerProxy("http://localhost:8001/")
    return _xmlrpc_client

# ─── SOAP helper ──────────────────────────────────────────────

def soap_call(port, operation, params_xml, secure=False):
    if secure:
        header = """
  <soapenv:Header>
    <wsse:Security xmlns:wsse="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd">
      <wsse:UsernameToken>
        <wsse:Username>admin</wsse:Username>
        <wsse:Password>secret123</wsse:Password>
      </wsse:UsernameToken>
    </wsse:Security>
  </soapenv:Header>"""
    else:
        header = ""

    body = f"""<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/">
  {header}
  <soapenv:Body>
    <{operation}>
      {params_xml}
    </{operation}>
  </soapenv:Body>
</soapenv:Envelope>"""

    r = requests.post(
        f"http://localhost:{port}/",
        data=body.encode("utf-8"),
        headers={"Content-Type": "text/xml", "SOAPAction": operation},
    )
    return r.text

# ─── Functii de apel ──────────────────────────────────────────

# ADD
def call_xmlrpc_add():        return get_xmlrpc_client().add(5, 3)
def call_soap_add():          return soap_call(8002, "add", "<a>5</a><b>3</b>")
def call_soap_sec_add():      return soap_call(8005, "add", "<a>5</a><b>3</b>", secure=True)
def call_rest_add():          return requests.get("http://localhost:8003/add", params={"a":5,"b":3}).json()
def call_graphql_add():       return requests.post("http://localhost:8004/graphql", json={"query":"{ add(a:5, b:3) }"}).json()

# PRODUCTS
def call_xmlrpc_products():   return json.loads(get_xmlrpc_client().get_products())
def call_soap_products():     return soap_call(8002, "get_products", "")
def call_soap_sec_products(): return soap_call(8005, "get_products", "", secure=True)
def call_rest_products():     return requests.get("http://localhost:8003/products").json()
def call_graphql_products():  return requests.post("http://localhost:8004/graphql", json={"query":"{ products { id name price } }"}).json()

# ECHO
def call_xmlrpc_echo():       return get_xmlrpc_client().echo("hello")
def call_soap_echo():         return soap_call(8002, "echo", "<message>hello</message>")
def call_soap_sec_echo():     return soap_call(8005, "echo", "<message>hello</message>", secure=True)
def call_rest_echo():         return requests.post("http://localhost:8003/echo", json={"message":"hello"}).json()
def call_graphql_echo():      return requests.post("http://localhost:8004/graphql", json={"query":'{ echo(message:"hello") }'}).json()

# ─── Runner ───────────────────────────────────────────────────

def run_test(name, func):
    print(f"  {name:<25} ({N_REQUESTS} req)...", end=" ", flush=True)
    rows = []
    for i in range(N_REQUESTS):
        try:
            m = measure(func)
            rows.append({
                "protocol":   name,
                "iteration":  i + 1,
                "latency_ms": m["latency_ms"],
                "cpu_pct":    m["cpu_pct"],
                "mem_mb":     m["mem_mb"],
            })
        except Exception as e:
            print(f"\n    EROARE iteratia {i+1}: {e}")
    if rows:
        avg = sum(r["latency_ms"] for r in rows) / len(rows)
        print(f"done  avg={avg:.2f}ms")
    return rows

def check_servers():
    checks = [
        ("XML-RPC (8001)", lambda: requests.get("http://localhost:8001/", timeout=2)),
        ("SOAP    (8002)", lambda: requests.get("http://localhost:8002/", timeout=2)),
        ("REST    (8003)", lambda: requests.get("http://localhost:8003/add?a=1&b=1", timeout=2)),
        ("GraphQL (8004)", lambda: requests.post("http://localhost:8004/graphql", json={"query":"{add(a:1,b:1)}"}, timeout=2)),
        ("SOAP-Sec(8005)", lambda: requests.post("http://localhost:8005/", data=b"<test/>", timeout=2)),
    ]
    all_ok = True
    for name, fn in checks:
        try:
            fn()
            print(f"  ✓ {name} - OK")
        except Exception:
            print(f"  ✗ {name} - NU RASPUNDE!")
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
    print("\n" + "="*58)
    print(f"{'Protocol':<25} {'Avg (ms)':>10} {'Min':>8} {'Max':>8}")
    print("="*58)
    for proto, lats in sorted(grouped.items()):
        print(f"{proto:<25} {sum(lats)/len(lats):>10.2f} {min(lats):>8.2f} {max(lats):>8.2f}")
    print("="*58)

def main():
    print("\n╔══════════════════════════════════════╗")
    print("║  Web Service PoC - Benchmark Runner  ║")
    print("╚══════════════════════════════════════╝\n")

    print("Verificare servere...")
    if not check_servers():
        print("\nPorneste mai intai serverele cu: python start_servers.py")
        return

    all_rows = []

    print("\n[Test 1/3] ADD(5, 3)")
    all_rows += run_test("XMLRPC_add",           call_xmlrpc_add)
    all_rows += run_test("SOAP_add",             call_soap_add)
    all_rows += run_test("SOAP_Secure_add",      call_soap_sec_add)
    all_rows += run_test("REST_add",             call_rest_add)
    all_rows += run_test("GraphQL_add",          call_graphql_add)

    print("\n[Test 2/3] GET_PRODUCTS (20 items)")
    all_rows += run_test("XMLRPC_products",          call_xmlrpc_products)
    all_rows += run_test("SOAP_products",            call_soap_products)
    all_rows += run_test("SOAP_Secure_products",     call_soap_sec_products)
    all_rows += run_test("REST_products",            call_rest_products)
    all_rows += run_test("GraphQL_products",         call_graphql_products)

    print("\n[Test 3/3] ECHO")
    all_rows += run_test("XMLRPC_echo",          call_xmlrpc_echo)
    all_rows += run_test("SOAP_echo",            call_soap_echo)
    all_rows += run_test("SOAP_Secure_echo",     call_soap_sec_echo)
    all_rows += run_test("REST_echo",            call_rest_echo)
    all_rows += run_test("GraphQL_echo",         call_graphql_echo)

    save_results(all_rows)
    print_summary(all_rows)
    print("\nRuleaza 'python benchmark/plot_results.py' pentru grafice.")

if __name__ == "__main__":
    main()