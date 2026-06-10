"""
REST Server - ruleaza pe portul 8003
Pornire: python servers/rest_server.py
"""
from flask import Flask, jsonify, request

app = Flask(__name__)

PRODUCTS = [
    {"id": i, "name": f"Product_{i}", "price": round(i * 1.5, 2)}
    for i in range(1, 21)
]

@app.route("/add", methods=["GET"])
def add():
    a = int(request.args.get("a", 0))
    b = int(request.args.get("b", 0))
    return jsonify({"result": a + b})

@app.route("/products", methods=["GET"])
def get_products():
    return jsonify(PRODUCTS)

@app.route("/echo", methods=["POST"])
def echo():
    data = request.get_json()
    msg  = data.get("message", "")
    return jsonify({"result": f"REST echo: {msg}"})

if __name__ == "__main__":
    print("REST server pornit pe portul 8003...")
    app.run(host="localhost", port=8003, debug=False)
