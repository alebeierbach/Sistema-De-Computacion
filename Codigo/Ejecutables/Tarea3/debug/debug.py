# debug/debug.py

from PIL import Image, ImageTk
import requests
from io import BytesIO
import tkinter as tk
import ctypes

# Cache: Diccionario global para almacenar las imágenes de las banderas que ya han sido descargadas.
flag_cache = {}

# --- Variables globales ---
gini_function = None

# URL base para obtener las banderas
FLAGS_BASE_URL = "https://raw.githubusercontent.com/stefangabos/world_countries/master/data/flags/48x48/"
COUNTRIES_DATA_URL = "https://raw.githubusercontent.com/stefangabos/world_countries/master/data/countries/en/countries.json"

root = None  # Inicia con None, se definirá después cuando crees la ventana

def get_flag_image(alpha2):
    """
    Devuelve una imagen de la bandera a partir del código alpha2.

    Este método primero revisa si la bandera ya está en el cache global. 
    Si está, devuelve la bandera desde el cache. Si no, realiza una solicitud HTTP
    para obtener la imagen de la bandera correspondiente y la guarda en el cache 
    para futuras solicitudes.

    Parámetros:
        alpha2 (str): El código de país en formato alpha2 (por ejemplo, "US" para Estados Unidos).
    
    Retorna:
        ImageTk.PhotoImage o None: Devuelve la bandera como un objeto PhotoImage si tiene éxito,
        de lo contrario retorna None si ocurre un error durante la carga.
    """
    # Preguntamos si la bandera ya está en el cache, entonces la devolvemos directamente.
    if alpha2 in flag_cache:
        return flag_cache[alpha2]

    # Construir la URL para obtener la bandera en formato PNG.
    flag_url = f"{FLAGS_BASE_URL}{alpha2.lower()}.png"
    try:
        # Hacer una solicitud HTTP para obtener la imagen de la bandera.
        response = requests.get(flag_url)
        img = Image.open(BytesIO(response.content)).resize((48, 48))
        flag = ImageTk.PhotoImage(img)
        # Guardar la bandera en el cache.
        flag_cache[alpha2] = flag
        return flag
    except Exception as e:
        # En caso de error, imprimir el error y retornar None.
        print(f"Error cargando bandera para {alpha2}: {e}")
        return None
    
def load_countries_from_github():
    """
    Carga datos de países desde un archivo JSON remoto en GitHub.

    Realiza una solicitud HTTP al recurso definido en `COUNTRIES_DATA_URL`,
    que debe contener una lista de objetos representando países.
    Por cada país, extrae los campos `alpha2`, `alpha3` y `name`, y agrega
    un campo `flag` con valor `None` (la bandera se puede cargar después).

    Returns:
        list[dict]: Una lista de diccionarios, cada uno representando un país
                    con las claves: 'alpha2', 'alpha3', 'name' y 'flag'.

    Side Effects:
        Imprime un mensaje de error si ocurre una excepción al cargar los datos.

    Note:
        Utiliza una variable global `root`, que debe estar definida fuera de la función.

    Example:
        >>> countries = load_countries_from_github()
        >>> countries[0]["alpha2"]
        'US'
    """
    global root  # Hacemos referencia al root global para asegurar que esté disponible

    try:
        response = requests.get(COUNTRIES_DATA_URL)
        response.raise_for_status()
        data = response.json()  # Esto es ahora una lista de países

        countries = []
        for info in data:
            country = {
                "alpha2": info.get("alpha2", "").upper(),
                "alpha3": info.get("alpha3", ""),
                "name": info.get("name", ""),
                "flag": None  # La cargaremos luego
            }

            countries.append(country)

        return countries

    except Exception as e:
        print(f"Error al cargar países: {e}")
        return []

def choose_backend():
    """
    Función que crea una ventana para que el usuario elija entre dos backends disponibles: ASM o C.

    Esta función usa Tkinter para mostrar una interfaz gráfica en la que el usuario puede seleccionar entre
    dos opciones (ASM o C). Luego de la selección, la ventana se cierra y se devuelve la elección del usuario.

    Returns:
        str: El backend seleccionado por el usuario. Puede ser "asm" o "c".
    """
    # Función interna que se ejecuta cuando se elige un backend (ASM o C)
    def set_backend(choice):
        nonlocal selected_backend  # Accede a la variable selected_backend de la función padre
        selected_backend = choice  # Guarda la elección del usuario
        backend_window.destroy()   # Cierra la ventana de selección

    selected_backend = None  # Variable para guardar la elección del backend
    backend_window = tk.Tk()  # Crea una nueva ventana principal de Tkinter
    backend_window.title("Seleccionar backend")  # Título de la ventana

    # Texto explicativo en la ventana
    label = tk.Label(backend_window, text="¿Con qué backend querés ejecutar?")
    label.pack(padx=20, pady=10)

    # Botón para elegir ASM
    btn_asm = tk.Button(backend_window, text="ASM", width=15, command=lambda: set_backend("asm"))
    btn_asm.pack(pady=5)

    # Botón para elegir C
    btn_c = tk.Button(backend_window, text="C", width=15, command=lambda: set_backend("c"))
    btn_c.pack(pady=5)

    backend_window.mainloop()  # Inicia el loop de la interfaz gráfica hasta que se cierre
    return selected_backend  # Devuelve la opción que eligió el usuario ("asm" o "c")

def init_library():
    """
    Inicializa la biblioteca compartida y asigna la función correspondiente según el backend seleccionado.

    Esta función carga una biblioteca compartida (.so) usando ctypes y configura los tipos de los
    argumentos y el valor de retorno para las funciones en ensamblador y C. Luego, le permite al usuario
    elegir qué backend usar (ASM o C) y asigna la función adecuada (según la elección) a la variable
    global `gini_function`.

    Raises:
        RuntimeError: Si no se selecciona un backend válido (ni ASM ni C).
    """
    global libgini, gini_function  # Usa las variables globales para acceder desde otros lados

    lib_path = "../include/libgini_asm.so"  # Ruta al archivo de la biblioteca compartida (.so)
    libgini = ctypes.CDLL(lib_path)  # Carga la biblioteca usando ctypes

    # Define los tipos de argumentos y retorno para la función en ensamblador
    libgini._gini_manipulation_asm.argtypes = [ctypes.c_float]  # Acepta un float como parámetro
    libgini._gini_manipulation_asm.restype = ctypes.c_int       # Devuelve un int

    # Define los tipos de argumentos y retorno para la función en C
    libgini._gini_manipulation_C.argtypes = [ctypes.c_float]
    libgini._gini_manipulation_C.restype = ctypes.c_int

    # Llama a la función para que el usuario elija qué backend usar (ASM o C)
    backend = choose_backend()

    # Según la elección del usuario, asigna la función correspondiente a gini_function
    if backend == "c":
        gini_function = libgini._gini_manipulation_C
    elif backend == "asm":
        gini_function = libgini._gini_manipulation_asm
    else:
        raise RuntimeError("No se seleccionó ningún backend.")