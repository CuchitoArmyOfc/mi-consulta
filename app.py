from flask import Flask, jsonify, request, render_template
import unicodedata
import os
from scraper import consultar_ruc_full, consultar_dni_full

app = Flask(__name__)


# ==========================
# NORMALIZAR TEXTO
# ==========================
def normalizar(texto):
    texto = unicodedata.normalize("NFD", texto)
    texto = texto.encode("ascii", "ignore").decode("utf-8")
    return texto.upper().strip()


# ==========================
# PARSEAR REGISTRO
# ==========================
def parse_linea(linea):
    d = linea.strip().split("|")

    while len(d) < 16:
        d.append("")

    ubic = d[9].split("-") if d[9] else ["", "", ""]

    while len(ubic) < 3:
        ubic.append("")

    return {
        "dni": d[0].strip(),
        "apellido_paterno": d[1].strip(),
        "apellido_materno": d[2].strip(),
        "nombres": d[3].strip(),
        "fecha_nacimiento": d[4].strip(),
        "ubigeo": d[8].strip(),
        "departamento": ubic[0].strip(),
        "provincia": ubic[1].strip(),
        "distrito": ubic[2].strip(),
        "estado_civil": d[12].strip(),
        "madre": d[14].strip(),
        "padre": d[15].strip(),
    }


# ==========================
# CARGAR BASE
# ==========================
def cargar_datos():
    personas = []
    try:
        with open("database/personas.txt", "r", encoding="utf-8") as archivo:
            for linea in archivo:
                if linea.strip():
                    personas.append(parse_linea(linea))
    except FileNotFoundError:
        print("No existe database/personas.txt")
    return personas


DB = cargar_datos()
DB_INDEX = {p["dni"]: p for p in DB}


# ==========================
# PAGINAS WEB (RENIEC LOCAL)
# ==========================
@app.route("/")
def index():
    return render_template("dni.html")


@app.route("/nombres")
def pagina_nombres():
    return render_template("nombres.html")


# ==========================
# PAGINAS WEB SUNAT
# ==========================
@app.route("/sunat/ruc")
def pagina_sunat_ruc():
    return render_template("sunat_ruc.html")


@app.route("/sunat/dni")
def pagina_sunat_dni():
    return render_template("sunat_dni.html")


# ==========================
# API BUSCADOR (DNI / NOMBRE LOCAL)
# ==========================
@app.route("/api/search")
def buscar():

    q = normalizar(request.args.get("q", ""))
    nombres = request.args.get("nombres", "")
    ap_paterno = request.args.get("apellido_paterno", "")
    ap_materno = request.args.get("apellido_materno", "")

    if not q:
        q = normalizar(f"{nombres} {ap_paterno} {ap_materno}")

    if not q:
        return jsonify({
            "success": False,
            "message": "Ingrese un nombre o DNI."
        }), 400

    page = int(request.args.get("page", 1))
    limit = int(request.args.get("limit", 10))
    page = max(page, 1)
    limit = max(1, min(limit, 100))

    # ---- BUSCAR POR DNI ----
    if q.isdigit() and len(q) == 8:
        persona = DB_INDEX.get(q)
        if persona:
            return jsonify({
                "success": True,
                "tipo_busqueda": "DNI",
                "total_resultados": 1,
                "data": [persona]
            })
        return jsonify({
            "success": True,
            "tipo_busqueda": "DNI",
            "total_resultados": 0,
            "data": []
        })

    # ---- BUSCAR POR NOMBRE ----
    palabras = q.split()
    resultados = []
    for persona in DB:
        texto = normalizar(
            f"{persona['nombres']} "
            f"{persona['apellido_paterno']} "
            f"{persona['apellido_materno']}"
        )
        if all(p in texto for p in palabras):
            resultados.append(persona)

    total = len(resultados)
    inicio = (page - 1) * limit
    fin = inicio + limit

    return jsonify({
        "success": True,
        "tipo_busqueda": "NOMBRE",
        "total_resultados": total,
        "paginacion": {
            "pagina": page,
            "por_pagina": limit,
            "total": total,
            "total_paginas": (total + limit - 1) // limit
        },
        "data": resultados[inicio:fin]
    })


# ==========================
# API SUNAT (RUC)
# ==========================
@app.route("/api/ruc")
def api_ruc():
    ruc = request.args.get("ruc", "").strip()

    if not ruc or len(ruc) != 11 or not ruc.isdigit():
        return jsonify({
            "success": False,
            "message": "Ingrese un RUC válido de 11 dígitos."
        }), 400

    try:
        datos = consultar_ruc_full(ruc)
        return jsonify({
            "success": True,
            "ruc": ruc,
            "data": datos
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "message": str(e)
        }), 500


# ==========================
# API SUNAT POR DNI
# ==========================
@app.route("/api/sunat-dni")
def api_sunat_dni():
    dni = request.args.get("dni", "").strip()

    if not dni or len(dni) != 8 or not dni.isdigit():
        return jsonify({
            "success": False,
            "message": "Ingrese un DNI válido de 8 dígitos."
        }), 400

    try:
        datos = consultar_dni_full(dni)
        return jsonify({
            "success": True,
            "data": datos
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "message": str(e)
        }), 500


# ==========================
# SALUD
# ==========================
@app.route("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "registros": len(DB)
    })


# ==========================
# EJECUTAR
# ==========================
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)