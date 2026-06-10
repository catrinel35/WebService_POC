"""
XML-RPC Server - ruleaza pe portul 8001
Pornire: python servers/xmlrpc_server.py
"""
from xmlrpc.server import SimpleXMLRPCServer

PRODUCTS = [
    {"id": i, "name": f"Product_{i}", "price": round(i * 1.5, 2)}
    for i in range(1, 21)
]

def add(a, b):
    return a + b

def get_products():
    # xmlrpc nu suporta liste de dict-uri direct, serializam ca string
    import json
    return json.dumps(PRODUCTS)

def echo(message):
    return f"XMLRPC echo: {message}"

if __name__ == "__main__":
    server = SimpleXMLRPCServer(("localhost", 8001), logRequests=False)
    server.register_function(add, "add")
    server.register_function(get_products, "get_products")
    server.register_function(echo, "echo")
    print("XML-RPC server pornit pe portul 8001...")
    server.serve_forever()
