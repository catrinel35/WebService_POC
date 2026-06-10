"""
GraphQL Server - ruleaza pe portul 8004
Pornire: python servers/graphql_server.py
"""
from flask import Flask, request, jsonify
import graphene
import json

app = Flask(__name__)

RAW_PRODUCTS = [
    {"id": i, "name": f"Product_{i}", "price": round(i * 1.5, 2)}
    for i in range(1, 21)
]

# --- Schema GraphQL ---

class Product(graphene.ObjectType):
    id    = graphene.Int()
    name  = graphene.String()
    price = graphene.Float()

class Query(graphene.ObjectType):

    add = graphene.Int(
        a=graphene.Int(required=True),
        b=graphene.Int(required=True)
    )
    products = graphene.List(Product)
    echo     = graphene.String(message=graphene.String(required=True))

    def resolve_add(root, info, a, b):
        return a + b

    def resolve_products(root, info):
        return [Product(**p) for p in RAW_PRODUCTS]

    def resolve_echo(root, info, message):
        return f"GraphQL echo: {message}"

schema = graphene.Schema(query=Query)

# --- Endpoint manual (fara flask-graphql deprecated) ---

@app.route("/graphql", methods=["POST"])
def graphql_endpoint():
    data  = request.get_json()
    query = data.get("query", "")
    variables = data.get("variables", {})
    result = schema.execute(query, variable_values=variables)
    response = {}
    if result.errors:
        response["errors"] = [str(e) for e in result.errors]
    if result.data is not None:
        response["data"] = result.data
    return jsonify(response)

if __name__ == "__main__":
    print("GraphQL server pornit pe portul 8004...")
    print("Endpoint: http://localhost:8004/graphql")
    app.run(host="localhost", port=8004, debug=False)
