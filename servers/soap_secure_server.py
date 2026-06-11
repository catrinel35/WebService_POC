"""
SOAP Secure Server - ruleaza pe portul 8005
Simuleaza WS-Security prin:
  - UsernameToken in SOAP Header (autentificare)
  - Timestamp in header (anti-replay)
  - Base64 encoding al payload-ului (simuleaza encryption overhead)

Conform paper-ului: "security features significantly increase communication costs"
(Novakouski et al., 2010)
"""
from flask import Flask, request, Response
import json
import xml.etree.ElementTree as ET
import base64
import hashlib
import time

app = Flask(__name__)

# Credentiale valide (WS-Security UsernameToken)
VALID_USERS = {
    "admin": "secret123",
    "user":  "pass456",
}

PRODUCTS = [
    {"id": i, "name": f"Product_{i}", "price": round(i * 1.5, 2)}
    for i in range(1, 21)
]

# ─── WS-Security helpers ──────────────────────────────────────

def parse_ws_security(root):
    """
    Extrage si valideaza UsernameToken din SOAP Header.
    Returneaza (ok: bool, eroare: str)
    """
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

    # Verificam credentialele
    if username not in VALID_USERS or VALID_USERS[username] != password:
        return False, "Credentiale invalide"

    # Verificam Timestamp (anti-replay) - optional, doar daca e prezent
    timestamp = security.find(f"{{{ns_wsu}}}Timestamp")
    if timestamp is not None:
        expires_el = timestamp.find(f"{{{ns_wsu}}}Expires")
        if expires_el is not None:
            # In productie am verifica daca nu e expirat
            # Aici doar simulam overhead-ul de parsare
            pass

    return True, "OK"

def encrypt_payload(data: str) -> str:
    """
    Simuleaza encryption overhead:
    Base64 encode + SHA256 hash (simuleaza XML Encryption overhead).
    In productie: XML Encryption cu AES-256.
    """
    encoded   = base64.b64encode(data.encode()).decode()
    signature = hashlib.sha256(data.encode()).hexdigest()
    return f"{encoded}|{signature}"

def decrypt_payload(data: str) -> str:
    """Decode payload 'criptat'."""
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
    # Adaugam timestamp in raspuns (WS-Security overhead)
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

# ─── Endpoint ─────────────────────────────────────────────────

@app.route("/", methods=["POST"])
def soap_secure_endpoint():
    xml_data = request.data

    try:
        root = ET.fromstring(xml_data)
    except ET.ParseError as e:
        return Response(soap_fault("Client", f"XML invalid: {e}"), mimetype="text/xml", status=400)

    # 1. Validare WS-Security
    ok, err = parse_ws_security(root)
    if not ok:
        return Response(soap_fault("wsse:InvalidSecurity", err), mimetype="text/xml", status=401)

    # 2. Extrage operatia din Body
    ns_env = "http://schemas.xmlsoap.org/soap/envelope/"
    body = root.find(f"{{{ns_env}}}Body")
    if body is None or len(list(body)) == 0:
        return Response(soap_fault("Client", "Body gol"), mimetype="text/xml", status=400)

    operation = list(body)[0]
    op_name   = operation.tag.split("}")[-1] if "}" in operation.tag else operation.tag
    params    = {child.tag.split("}")[-1]: child.text for child in operation}

    # 3. Executa operatia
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
    app.run(host="localhost", port=8005, debug=False)
