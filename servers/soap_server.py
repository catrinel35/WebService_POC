"""
SOAP Server - ruleaza pe portul 8002
Implementare manuala cu Flask + XML pur (fara spyne)
"""
from flask import Flask, request, Response
import json
import xml.etree.ElementTree as ET

app = Flask(__name__)

PRODUCTS = [
    {"id": i, "name": f"Product_{i}", "price": round(i * 1.5, 2)}
    for i in range(1, 21)
]

WSDL = """<?xml version="1.0" encoding="UTF-8"?>
<definitions xmlns="http://schemas.xmlsoap.org/wsdl/"
             xmlns:soap="http://schemas.xmlsoap.org/wsdl/soap/"
             xmlns:tns="webservice.poc"
             targetNamespace="webservice.poc" name="WebServicePOC">
  <message name="addRequest">
    <part name="a" type="xsd:int"/>
    <part name="b" type="xsd:int"/>
  </message>
  <message name="addResponse">
    <part name="return" type="xsd:int"/>
  </message>
  <portType name="WebServicePOC">
    <operation name="add">
      <input message="tns:addRequest"/>
      <output message="tns:addResponse"/>
    </operation>
  </portType>
  <binding name="WebServicePOCBinding" type="tns:WebServicePOC">
    <soap:binding style="rpc" transport="http://schemas.xmlsoap.org/soap/http"/>
    <operation name="add">
      <soap:operation soapAction="add"/>
    </operation>
  </binding>
  <service name="WebServicePOC">
    <port name="WebServicePOCPort" binding="tns:WebServicePOCBinding">
      <soap:address location="http://localhost:8002/"/>
    </port>
  </service>
</definitions>"""

def soap_response(body_content):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/">
  <soapenv:Body>
    {body_content}
  </soapenv:Body>
</soapenv:Envelope>"""

def parse_soap_body(xml_data):
    """Extrage operatia si parametrii din request-ul SOAP."""
    root = ET.fromstring(xml_data)
    ns = {"soapenv": "http://schemas.xmlsoap.org/soap/envelope/"}
    body = root.find("soapenv:Body", ns)
    if body is None:
        body = root.find("{http://schemas.xmlsoap.org/soap/envelope/}Body")
    # primul copil al Body-ului e operatia
    operation = list(body)[0]
    op_name = operation.tag.split("}")[-1] if "}" in operation.tag else operation.tag
    params = {child.tag.split("}")[-1]: child.text for child in operation}
    return op_name, params

@app.route("/", methods=["GET"])
def wsdl():
    return Response(WSDL, mimetype="text/xml")

@app.route("/", methods=["POST"])
def soap_endpoint():
    xml_data = request.data
    try:
        op_name, params = parse_soap_body(xml_data)

        if op_name == "add":
            result = int(params.get("a", 0)) + int(params.get("b", 0))
            body = f"<addResponse><return>{result}</return></addResponse>"

        elif op_name == "get_products":
            body = f"<get_productsResponse><return>{json.dumps(PRODUCTS)}</return></get_productsResponse>"

        elif op_name == "echo":
            msg = params.get("message", "")
            body = f"<echoResponse><return>SOAP echo: {msg}</return></echoResponse>"

        else:
            body = "<faultResponse><faultstring>Unknown operation</faultstring></faultResponse>"

    except Exception as e:
        body = f"<faultResponse><faultstring>{str(e)}</faultstring></faultResponse>"

    return Response(soap_response(body), mimetype="text/xml")

if __name__ == "__main__":
    print("SOAP server pornit pe portul 8002...")
    print("WSDL disponibil la: http://localhost:8002/")
    app.run(host="localhost", port=8002, debug=False)
