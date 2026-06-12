from xmlrpc.server import SimpleXMLRPCServer
import socketserver
import json

PRODUCTS = [
    {"id": i, "name": f"Product_{i}", "price": round(i * 1.5, 2)}
    for i in range(1, 21)
]

def add(a, b):
    return a + b

def get_products():
    return json.dumps(PRODUCTS)

def echo(message):
    return f"XMLRPC echo: {message}"

class FastXMLRPCServer(SimpleXMLRPCServer):
    allow_reuse_address = True
    timeout = 0.5

if __name__ == "__main__":
    server = FastXMLRPCServer(
        ("localhost", 8001),
        logRequests=False,
        allow_none=True
    )
    server.register_function(add, "add")
    server.register_function(get_products, "get_products")
    server.register_function(echo, "echo")
    print("XML-RPC server pornit pe portul 8001...")
    server.serve_forever()
