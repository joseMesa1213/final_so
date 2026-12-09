#!/usr/bin/env python3
"""Escribe en stdout el esquema OpenAPI de la API, en JSON ordenado y estable.

Sirve para comprobar que un refactor no cambia el contrato HTTP: se genera el
esquema antes y después del cambio y se comparan con diff. No necesita base de
datos, porque el esquema se arma a partir de las rutas y los modelos.

Uso (desde backend/): .venv/bin/python ../trabajo-so/scripts/openapi.py > openapi.json
"""

import json
import sys

from smarthive.api.app import create_app
from smarthive.config import Settings

app = create_app(Settings(jwt_secret="solo-para-generar-el-esquema"))
json.dump(app.openapi(), sys.stdout, indent=2, sort_keys=True, ensure_ascii=False)
sys.stdout.write("\n")
