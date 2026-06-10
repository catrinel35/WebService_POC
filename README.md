# Web Service PoC — Benchmark

Proiect pentru compararea performantei protocoalelor:
**XML-RPC | SOAP | REST | GraphQL**

Bazat pe paper-ul: *"A Study of the State-of-the-Art Approaches and Performance Tests
for Web Service Invocations"*

---

## Structura proiectului

```
webservice_poc/
├── servers/
│   ├── xmlrpc_server.py    # server XML-RPC  (port 8001)
│   ├── soap_server.py      # server SOAP     (port 8002)
│   ├── rest_server.py      # server REST     (port 8003)
│   └── graphql_server.py   # server GraphQL  (port 8004)
├── benchmark/
│   ├── metrics.py          # colectare metrici
│   ├── runner.py           # rulare teste
│   └── plot_results.py     # generare grafice
├── results/
│   ├── results.csv         # date brute (generat dupa rulare)
│   ├── 01_latency_avg.png  # grafic latenta medie
│   ├── 02_latency_boxplot.png
│   ├── 03_cpu_usage.png
│   └── 04_throughput.png
├── start_servers.py        # porneste toate serverele deodata
└── requirements.txt
```

---

## Setup in PyCharm

### 1. Deschide proiectul
- **File → Open** → selecteaza folderul `webservice_poc`

### 2. Creaza un Virtual Environment
- **File → Settings → Project → Python Interpreter**
- Click pe rotita → **Add Interpreter → Add Local Interpreter**
- Alege **Virtualenv Environment** → **OK**

### 3. Instaleaza dependentele
Deschide **Terminal** (tab-ul din jos) si ruleaza:

```bash
pip install -r requirements.txt
```

---

## Cum rulezi

### Pasul 1 — Porneste toate serverele
Intr-un terminal PyCharm:

```bash
python start_servers.py
```

Lasa acest terminal deschis.

### Pasul 2 — Ruleaza benchmark-ul
Deschide un **nou terminal** (butonul `+`):

```bash
python benchmark/runner.py
```

Dureaza ~1-2 minute pentru 100 de request-uri per protocol.

### Pasul 3 — Genereaza graficele
```bash
python benchmark/plot_results.py
```

Graficele apar in folderul `results/`.

---

## Metrici masurate

| Metrica        | Descriere                                  |
|----------------|--------------------------------------------|
| Latenta (ms)   | Timpul de raspuns per request              |
| Throughput     | Request-uri estimate pe secunda            |
| CPU (%)        | Utilizarea procesorului in timpul apelului |
| Memorie (MB)   | Variatia memoriei RAM                      |

---

## Teste efectuate

Fiecare protocol este testat cu 3 operatii (x100 request-uri):

1. **ADD(5, 3)** — operatie aritmetica simpla
2. **GET_PRODUCTS** — returnare lista de 20 obiecte (date complexe)
3. **ECHO("hello")** — transmitere si primire string

---

## Rezultate asteptate (conform literaturii)

- **REST** → latenta mica, throughput mare, simplu
- **SOAP** → overhead XML mare, latenta crescuta
- **XML-RPC** → similar SOAP dar mai simplu
- **GraphQL** → CPU mai mic, latenta mai mare decat REST

---

## Troubleshooting

**"Connection refused" la runner.py**
→ Serverele nu sunt pornite. Ruleaza `python start_servers.py` mai intai.

**ImportError: No module named 'spyne'**
→ Ruleaza `pip install -r requirements.txt` in venv-ul activ.

**Port deja ocupat**
→ Opreste orice proces pe portul respectiv:
```bash
# Windows
netstat -ano | findstr :8001
taskkill /PID <PID> /F

# Linux/Mac
lsof -i :8001
kill -9 <PID>
```
