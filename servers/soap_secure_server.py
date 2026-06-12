from flask import Flask, request, Response
import json
import xml.etree.ElementTree as ET
import base64
import hashlib
import time

app = Flask(__name__)

VALID_USERS = {
    "admin": "secret123",
    "user":  "pass456",
}

PRODUCTS = [
    {"id": i, "name": f"Product_{i}", "price": round(i * 1.5, 2)}
    for i in range(1, 21)
]


def parse_ws_security(root):

    ns_env  = "http://schemas.xmlsoap.org/soap/envelope/"
    ns_wsse = "http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd"
    ns_wsu  = "http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-utility-1.0.xsd"

    header = root.find(f"{{{ns_env}}}Header")
    if header is None:
        return False, "Lipseste SOAP Header"

    security = header.find(f"{{{ns_wsse}}}Security")
    if security is None:
        return False, "Lipseste WS-Security element"

    token = security.find(f"{{{ns_wsse}}}UsernameToken")
    if token is None:
        return False, "Lipseste UsernameToken"

    username_el = token.find(f"{{{ns_wsse}}}Username")
    password_el = token.find(f"{{{ns_wsse}}}Password")

    if username_el is None or password_el is None:
        return False, "Username sau Password lipsa"

    username = username_el.text
    password = password_el.text

    if username not in VALID_USERS or VALID_USERS[username] != password:
        return False, "Credentiale invalide"

    timestamp = security.find(f"{{{ns_wsu}}}Timestamp")
    if timestamp is not None:
        expires_el = timestamp.find(f"{{{ns_wsu}}}Expires")
        if expires_el is not None:
            pass

    return True, "OK"

def encrypt_payload(data: str) -> str:
    encoded   = base64.b64encode(data.encode()).decode()
    signature = hashlib.sha256(data.encode()).hexdigest()
    return f"{encoded}|{signature}"

def decrypt_payload(data: str) -> str:
    encoded = data.split("|")[0]
    return base64.b64decode(encoded.encode()).decode()

def soap_fault(code, message):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/">
  <soapenv:Body>
    <soapenv:Fault>
      <faultcode>{code}</faultcode>
      <faultstring>{message}</faultstring>
    </soapenv:Fault>
  </soapenv:Body>
</soapenv:Envelope>"""

def soap_response(body_content):
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                  xmlns:wsu="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-utility-1.0.xsd">
  <soapenv:Header>
    <wsu:Timestamp>
      <wsu:Created>{ts}</wsu:Created>
    </wsu:Timestamp>
  </soapenv:Header>
  <soapenv:Body>
    {body_content}
  </soapenv:Body>
</soapenv:Envelope>"""


@app.route("/", methods=["POST"])
def soap_secure_endpoint():
    xml_data = request.data

    try:
        root = ET.fromstring(xml_data)
    except ET.ParseError as e:
        return Response(soap_fault("Client", f"XML invalid: {e}"), mimetype="text/xml", status=400)

    ok, err = parse_ws_security(root)
    if not ok:
        return Response(soap_fault("wsse:InvalidSecurity", err), mimetype="text/xml", status=401)

    ns_env = "http://schemas.xmlsoap.org/soap/envelope/"
    body = root.find(f"{{{ns_env}}}Body")
    if body is None or len(list(body)) == 0:
        return Response(soap_fault("Client", "Body gol"), mimetype="text/xml", status=400)

    operation = list(body)[0]
    op_name   = operation.tag.split("}")[-1] if "}" in operation.tag else operation.tag
    params    = {child.tag.split("}")[-1]: child.text for child in operation}

    if op_name == "add":
        result  = int(params.get("a", 0)) + int(params.get("b", 0))
        payload = str(result)
        enc     = encrypt_payload(payload)
        body_content = f"<addResponse><return encrypted='true'>{enc}</return></addResponse>"

    elif op_name == "get_products":
        payload = json.dumps(PRODUCTS)
        enc     = encrypt_payload(payload)
        body_content = f"<get_productsResponse><return encrypted='true'>{enc}</return></get_productsResponse>"

    elif op_name == "echo":
        msg     = params.get("message", "")
        payload = f"SOAP-Secure echo: {msg}"
        enc     = encrypt_payload(payload)
        body_content = f"<echoResponse><return encrypted='true'>{enc}</return></echoResponse>"

    else:
        return Response(soap_fault("Client", "Operatie necunoscuta"), mimetype="text/xml", status=400)

    return Response(soap_response(body_content), mimetype="text/xml")

if __name__ == "__main__":
    print("SOAP Secure server pornit pe portul 8005...")
    print("Securitate: WS-Security UsernameToken + payload encryption simulat")
    app.run(host="localhost", port=8005, debug=False, threaded=True, use_reloader=False)
