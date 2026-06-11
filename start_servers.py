"""
Script pentru pornirea tuturor serverelor simultan.
Rulare: python start_servers.py
Oprire: Ctrl+C
"""
import subprocess, sys, os, time, signal

BASE = os.path.dirname(os.path.abspath(__file__))

SERVERS = [
    ("XML-RPC     (8001)", [sys.executable, os.path.join(BASE, "servers", "xmlrpc_server.py")]),
    ("SOAP        (8002)", [sys.executable, os.path.join(BASE, "servers", "soap_server.py")]),
    ("REST        (8003)", [sys.executable, os.path.join(BASE, "servers", "rest_server.py")]),
    ("GraphQL     (8004)", [sys.executable, os.path.join(BASE, "servers", "graphql_server.py")]),
    ("SOAP-Secure (8005)", [sys.executable, os.path.join(BASE, "servers", "soap_secure_server.py")]),
]

processes = []

def shutdown(sig=None, frame=None):
    print("\nOprire servere...")
    for proc in processes:
        proc.terminate()
    sys.exit(0)

signal.signal(signal.SIGINT,  shutdown)
signal.signal(signal.SIGTERM, shutdown)

if __name__ == "__main__":
    print("Pornire servere...\n")
    for name, cmd in SERVERS:
        proc = subprocess.Popen(cmd)
        processes.append(proc)
        print(f"  ✓ {name} pornit (PID {proc.pid})")
        time.sleep(0.5)
    print("\nToate serverele ruleaza. Apasa Ctrl+C pentru a le opri.\n")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        shutdown()
