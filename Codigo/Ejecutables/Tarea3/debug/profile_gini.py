"""
profile_gini.py: Script para análisis de rendimiento de funciones en Python, C y Assembler.

Descripción:
Este script realiza un análisis de rendimiento (*profiling*) de un programa que integra una API REST del Banco Mundial
con funciones implementadas en C y Assembler para procesar índices de Gini. El objetivo es medir el impacto de las operaciones
en Python (como la solicitud HTTP) y comparar el rendimiento de dos implementaciones nativas (`_gini_manipulation_C` y
`_gini_manipulation_asm`) que convierten un valor float a entero y le suman 1.

Funcionalidad:
1. **Obtención de Datos**: Utiliza la biblioteca `requests` para consultar la API del Banco Mundial y obtener el índice de Gini
   de un país (por ejemplo, Argentina, `ARG`) en el rango de años 1960-2025.
2. **Procesamiento**: Carga una biblioteca compartida (`libgini_asm.so`) mediante `ctypes` y procesa los valores obtenidos usando
   dos implementaciones: una en C (`_gini_manipulation_C`) y otra en Assembler (`_gini_manipulation_asm`).
3. **Profiling**:
   - Usa `cProfile` para perfilar el tiempo de ejecución del código Python, guardando los resultados en `profile_results.prof`.
   - Mide el rendimiento de las funciones nativas con `time.perf_counter()`, ejecutando múltiples iteraciones para obtener tiempos
     promedio por llamada.
4. **Verificación**: Compara los resultados de ambas implementaciones para asegurar consistencia en los valores devueltos.

Estructura:
- `_gini_manipulation(num)`: Función que invoca la implementación nativa seleccionada (`gini_function`).
- `measure_gini_function(implementation, values, iterations)`: Mide el tiempo promedio de una implementación nativa.
- `main()`: Función principal que coordina la obtención de datos, procesamiento y análisis de rendimiento.
- Bloque `if __name__ == "__main__"`: Ejecuta el *profiling* con `cProfile` y muestra los resultados.

Consideraciones:
- **Limitaciones de `cProfile`**: Solo mide el tiempo en Python, no el interno de las funciones nativas. Por ello, se usa
  `time.perf_counter()` para medir específicamente las implementaciones en C y Assembler.
- **Datos de la API**: El rango 1960-2025 puede devolver pocos datos, lo que limita las mediciones de rendimiento. Por eso mismo se
    consultan datos de un país anteriormente analizado.
- **Dependencias**: Requiere `requests`, `ctypes`, y la biblioteca compartida `libgini_asm.so` en la ruta especificada.
- **Ejecución**: Ejecutar con `python3 profile_gini.py`. Los resultados de *profiling* se pueden visualizar con `snakeviz`.
"""
import requests
import ctypes
import cProfile
import pstats
import time
from statistics import mean

# Variable global para la función seleccionada
gini_function = None

def _gini_manipulation(num):
    """Invoca la función seleccionada (C o Assembler) con un valor float."""
    if gini_function is None:
        raise ValueError("gini_function no está inicializada")
    return gini_function(num)

def measure_gini_function(implementation, values, iterations=1000):
    """
    Mide el tiempo de ejecución de una implementación de gini_function.

    Args:
        implementation: Función en C o Assembler (_gini_manipulation_C o _gini_manipulation_asm).
        values (list): Lista de valores float para procesar.
        iterations (int): Número de iteraciones por valor.

    Returns:
        float: Tiempo promedio por llamada en segundos.
    """
    times = []
    for value in values:
        start = time.perf_counter()
        for _ in range(iterations):
            implementation(float(value))
        end = time.perf_counter()
        times.append((end - start) / iterations)
    return mean(times)

def main():
    """Función principal para cargar la biblioteca, obtener datos y procesarlos."""
    global gini_function

    # Cargar la biblioteca compartida
    lib_path = "../include/libgini_asm.so"
    try:
        libgini = ctypes.CDLL(lib_path)
    except OSError as e:
        print(f"Error al cargar la biblioteca: {e}")
        return

    # Configurar tipos para la función en Assembler
    libgini._gini_manipulation_asm.argtypes = [ctypes.c_float]
    libgini._gini_manipulation_asm.restype = ctypes.c_int

    # Configurar tipos para la función en C
    libgini._gini_manipulation_C.argtypes = [ctypes.c_float]
    libgini._gini_manipulation_C.restype = ctypes.c_int

    # Obtener datos de la API
    country_code = "ARG"
    url = f"https://api.worldbank.org/v2/en/country/{country_code}/indicator/SI.POV.GINI?format=json&date=1960:2025&per_page=32500&page=1"
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as e:
        print(f"Error en la solicitud HTTP: {e}")
        return

    valid_values = []
    for entry in data[1]:
        value = entry.get('value')
        if value is not None:
            try:
                valid_values.append(float(value))
            except (ValueError, TypeError):
                continue
    
    # Procesamiento con ambas implementaciones
    gini_values_asm = {}
    gini_values_c = {}

    for i, value in enumerate(valid_values):
        gini_function = libgini._gini_manipulation_asm
        gini_values_asm[f"data_{i}"] = _gini_manipulation(value)

        gini_function = libgini._gini_manipulation_C
        gini_values_c[f"data_{i}"] = _gini_manipulation(value)

    
    # Medir rendimiento de ambas implementaciones
    if valid_values:
        print("Midiendo rendimiento...")
        asm_time = measure_gini_function(libgini._gini_manipulation_asm, valid_values)
        c_time = measure_gini_function(libgini._gini_manipulation_C, valid_values)
        print(f"Tiempo promedio por llamada (Assembler): {asm_time:.9f} segundos")
        print(f"Tiempo promedio por llamada (C): {c_time:.9f} segundos")
        print(f"Diferencia (C - Assembler): {(c_time - asm_time):.9f} segundos")

        # Verificar diferencias en valores (por si alguna implementación da resultados distintos)
        differences = {
            key: (gini_values_c[key], gini_values_asm[key])
            for key in gini_values_c
            if gini_values_c[key] != gini_values_asm[key]
        }
        if differences:
            print("\n⚠️ Diferencias encontradas entre las implementaciones:")
            for key, (val_c, val_asm) in differences.items():
                print(f"{key}: C = {val_c}, ASM = {val_asm}")
        else:
            print("\n✅ Ambas implementaciones devuelven los mismos resultados.")

    else:
        print("No se encontraron datos válidos para el análisis de rendimiento.")

if __name__ == "__main__":
    # Ejecutar cProfile y guardar resultados
    profiler = cProfile.Profile()
    profiler.enable()
    main()
    profiler.disable()

    stats = pstats.Stats(profiler).sort_stats('cumtime')
    stats.dump_stats('profile_results.prof')  # Guardar en archivo
    stats.print_stats()  # Mostrar en consola