#!/bin/bash

# Paso 0: Ir al directorio del script
cd "$(dirname "$0")"

# Paso 1: Compilar el código en ensamblador (nasm) a formato ELF de 64 bits
echo "Compilando gini.asm..."
nasm -f elf64 -o gini_asm.o gini.asm

# Paso 2: Compilar el wrapper en C como objeto con soporte para posición independiente (necesario para librerías compartidas)
echo "Compilando gini.c..."
gcc -fPIC -c -o gini_wrapper.o gini.c

# Paso 3: Crear la biblioteca compartida libgini_asm.so
echo "Generando libgini_asm.so..."
gcc -shared -o libgini_asm.so gini_wrapper.o gini_asm.o

# Paso 4: Mover la biblioteca compartida al directorio include
echo "Moviendo la biblioteca a ../include/..."
mv libgini_asm.so ../include/

# Paso 5: Verificar la información del archivo generado
echo "Verificando el archivo generado:"
file ../include/libgini_asm.so

# Paso 6: Ejecutar el servidor Flask en segundo plano
echo "Iniciando la API Flask..."
cd ../api
python3 server.py &  # ← se ejecuta en segundo plano
FLASK_PID=$!
cd ../src

# Esperar un poco para que Flask arranque (opcional)
sleep 2

# Paso 7: Regenerar el archivo countries.json
echo "Regenerando data/countries.json desde la API..."
mkdir -p ../data
curl -s http://127.0.0.1:5000/paises -o ../data/countries.json

# Paso 8: Ejecutar el programa principal en Python
echo "Ejecutando la app GINI..."
python3 main.py

# Paso 8: Al cerrar la app, matar el servidor Flask
echo "Finalizando la API Flask..."
kill $FLASK_PID
