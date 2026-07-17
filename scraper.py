import requests

TOKEN = "sk_17465.Cp3L2FTtYqbzkNvyths1luJzba40LQhT"
BASE = "https://api.decolecta.com/v1"

HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json",
}

def _get(url, params):
    try:
        r = requests.get(url, headers=HEADERS, params=params, timeout=15)
        if r.status_code == 200:
            return r.json()
        return {"codigo_http": r.status_code, "respuesta": r.text, "url": r.url}
    except Exception as e:
        return {"error": str(e)}


# ---------- Calcular RUC desde DNI ----------
def calcular_ruc_desde_dni(dni: str) -> str:
    base = "10" + dni.zfill(8)
    factores = [5, 4, 3, 2, 7, 6, 5, 4, 3, 2]
    suma = sum(int(d) * f for d, f in zip(base, factores))
    resto = suma % 11
    digito = 11 - resto
    if digito == 10:
        digito = 0
    elif digito == 11:
        digito = 1
    return base + str(digito)


# ---------- DNI (RENIEC básico) ----------
def consultar_dni(dni: str) -> dict:
    return _get(f"{BASE}/reniec/dni", {"numero": dni})


# ---------- DNI COMPLETO (RENIEC + RUC full) ----------
def consultar_dni_full(dni: str) -> dict:
    datos_reniec = consultar_dni(dni)
    ruc = calcular_ruc_desde_dni(dni)
    datos_sunat = consultar_ruc_full(ruc)
    return {
        "dni": dni,
        "ruc_asociado": ruc,
        "reniec": datos_reniec,
        "sunat": datos_sunat,
    }


# ---------- RUC básico ----------
def consultar_ruc(ruc: str) -> dict:
    return _get(f"{BASE}/sunat/ruc", {"numero": ruc})


# ---------- RUC COMPLETO ----------
def consultar_ruc_full(ruc: str) -> dict:
    return _get(f"{BASE}/sunat/ruc/full", {"numero": ruc})