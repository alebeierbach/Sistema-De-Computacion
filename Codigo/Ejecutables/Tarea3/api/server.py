"""
Con este programa se cargan los datos del archivo .json a un servidor
para consultar los datos desde ahí.
En caso de falla, se utiliza coutries.json.
"""

from flask import Flask, jsonify, request
import json
import os

app = Flask(__name__)

# Ruta del archivo JSON
DATA_FILE = os.path.join(os.path.dirname(__file__), '../data/countries.json')

# Cargar países desde archivo
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

# Guardar países en archivo
def save_data(paises):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(paises, f, indent=4)

# Base de datos en memoria
paises = load_data()

# Ruta base
@app.get("/")
def home():
    return jsonify({"mensaje": "API de países activa"})

# Obtener todos los países
@app.route('/paises', methods=['GET'])
def get_paises():
    return jsonify(paises)

# Obtener un país por ID
@app.route('/paises/<int:id>', methods=['GET'])
def get_pais(id):
    pais = next((p for p in paises if p['id'] == id), None)
    if pais:
        return jsonify(pais)
    return jsonify({'mensaje': 'País no encontrado'}), 404

# Agregar un nuevo país
@app.route('/paises', methods=['POST'])
def add_pais():
    data = request.get_json()
    if any(p['id'] == data['id'] for p in paises):
        return jsonify({'mensaje': 'ID ya existe'}), 400
    paises.append(data)
    save_data(paises)
    return jsonify(data), 201

# Actualizar un país
@app.route('/paises/<int:id>', methods=['PUT'])
def update_pais(id):
    data = request.get_json()
    for idx, pais in enumerate(paises):
        if pais['id'] == id:
            paises[idx] = data
            save_data(paises)
            return jsonify(data)
    return jsonify({'mensaje': 'País no encontrado'}), 404

# Eliminar un país
@app.route('/paises/<int:id>', methods=['DELETE'])
def delete_pais(id):
    global paises
    paises = [p for p in paises if p['id'] != id]
    save_data(paises)
    return jsonify({'mensaje': 'País eliminado'})

if __name__ == '__main__':
    app.run(debug=True)
