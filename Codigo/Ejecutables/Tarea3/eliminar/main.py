from flask import Flask, jsonify, request

app = Flask(__name__)

# Base de datos en memoria (lista)
paises = []

@app.get("/") # Se debe agregar para que no aparezca el Not Found!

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
    return jsonify(data), 201

# Actualizar un país
@app.route('/paises/<int:id>', methods=['PUT'])
def update_pais(id):
    data = request.get_json()
    for idx, pais in enumerate(paises):
        if pais['id'] == id:
            paises[idx] = data
            return jsonify(data)
    return jsonify({'mensaje': 'País no encontrado'}), 404

# Eliminar un país
@app.route('/paises/<int:id>', methods=['DELETE'])
def delete_pais(id):
    global paises
    paises = [p for p in paises if p['id'] != id]
    return jsonify({'mensaje': 'País eliminado'})

if __name__ == '__main__':
    app.run(debug=True)
