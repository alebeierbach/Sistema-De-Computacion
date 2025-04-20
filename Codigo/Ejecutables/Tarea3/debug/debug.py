# debug/debug.py
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt

from PIL import Image, ImageTk
import requests
from io import BytesIO
import tkinter as tk
import ctypes

# Cache: Diccionario global para almacenar las imágenes de las banderas que ya han sido descargadas.
flag_cache = {}

# --- Variables globales ---
gini_function = None
gini_dict = {}
graph_window = None
graph_canvas = None
fig = None
ax = None
canvas = None
countries = []  # Lista de países cargada desde GitHub
selected_country = None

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
    
def _gini_manipulation(num):
    """
    Manipula el valor de entrada usando la función `gini_function` seleccionada.

    Esta función recibe un número y lo pasa a través de la función correspondiente a la variable global
    `gini_function`, que puede ser la versión en ASM o en C, dependiendo de la elección del usuario.

    Args:
        num (float): El número que se va a procesar por la función `gini_function`.

    Returns:
        int: El resultado de la manipulación, según la función seleccionada (ASM o C).
    """
    return gini_function(num)

def get_gini(country_code):
    """
    Obtiene el valor del índice de Gini para un código de país dado desde la API del Banco Mundial.

    Realiza una solicitud HTTP a la API del Banco Mundial ('https://api.worldbank.org/v2/en/') para obtener 
    los datos del índice de Gini para un país específico. Si la respuesta es válida y contiene datos, 
    la función manipula los valores usando la función correspondiente (ASM o C) y los devuelve organizados por año.

    Args:
        country_code (str): El código alfa-3 del país, como 'USA' para Estados Unidos.

    Returns:
        dict or None: Un diccionario con los años como claves y los valores del índice de Gini manipulados
        como valores. Devuelve `None` si no hay datos disponibles o si ocurre un error.
        
    Raises:
        requests.RequestException: Si hay un error en la solicitud HTTP.
        IndexError, ValueError: Si los datos de la respuesta no son válidos.
    """

    try:
        # Construye la URL para la API del Banco Mundial
        url = f"https://api.worldbank.org/v2/en/country/{country_code}/indicator/SI.POV.GINI?format=json&date=2011:2020&per_page=32500&page=1"
        
        # Realiza la petición HTTP
        response = requests.get(url)
        response.raise_for_status()  # Lanza excepción si la respuesta no fue 200

        data = response.json()  # Parsea la respuesta JSON

        # Verifica que la respuesta tenga al menos dos elementos y que el segundo sea una lista de datos
        if len(data) < 2 or not isinstance(data[1], list):
            print(f"{country_code} no tiene datos válidos en la respuesta de la API.")
            return None

        # Extrae los valores disponibles y les aplica la función de manipulación (C o ASM)
        gini_values = {}
        for entry in data[1]:
            value = entry.get('value')
            if value is not None:
                try:
                    # Asegurarse de que el valor sea numérico y que _gini_manipulation devuelva un valor válido
                    manipulated_value = _gini_manipulation(float(value))
                    if manipulated_value is not None and isinstance(manipulated_value, (int, float)):
                        gini_values[entry['date']] = manipulated_value
                    else:
                        print(f"Valor no graficable para {country_code} en el año {entry['date']}: {manipulated_value}")
                except (ValueError, TypeError) as e:
                    print(f"Error al procesar el valor para {country_code} en el año {entry['date']}: {e}")
                    continue

        # Si después del filtrado no quedó nada, también lo tratamos como sin datos útiles
        if not gini_values:
            print(f"{country_code} no tiene datos disponibles para los años seleccionados.")
            return None

        return gini_values

    except (requests.RequestException, IndexError, ValueError) as e:
        print(f"Error fetching Gini index for {country_code}: {e}")
        return None  # Si algo falla, devuelve None
    
def clear_graph():
    global gini_dict
    gini_dict.clear()
    if ax is not None:
        ax.clear()
        ax.set_xlabel('Year')
        ax.set_ylabel('GINI Index')
        ax.set_title('GINI Index Over Years')
        ax.grid(True)
        canvas.draw()

def plot_graph():
    """
    Dibuja el gráfico del índice de Gini (obtenido desde la API del Banco Mundial) para los países seleccionados.

    Esta función genera un gráfico utilizando `matplotlib` que muestra la evolución del índice de Gini a lo largo de los años
    para los países almacenados en el diccionario `gini_dict`. Si la ventana del gráfico no existe o ha sido cerrada, se crea una nueva.

    El gráfico se actualiza con los datos actuales, mostrando una línea por cada país, con los años en el eje X y el índice de Gini
    en el eje Y. También ajusta las escalas de los ejes según los valores disponibles.

    Returns:
        None: La función no devuelve ningún valor. El gráfico se dibuja directamente en una ventana de la interfaz gráfica.

    Side effects:
        - Modifica la ventana y el lienzo globales `graph_window`, `graph_canvas`, y `canvas`.
        - Redibuja el gráfico en la ventana si ya existe o si se crea una nueva.
    """
    global graph_window, graph_canvas, fig, ax, canvas

    # Crear ventana solo si no existe o fue cerrada
    if graph_window is None or not graph_window.winfo_exists():
        graph_window = tk.Toplevel()
        graph_window.title("GINI Index Graph")

        graph_canvas = tk.Frame(graph_window)
        graph_canvas.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        fig, ax = plt.subplots(figsize=(8, 6))
        canvas = FigureCanvasTkAgg(fig, master=graph_canvas)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        # En plot_graph(), después de crear graph_canvas
        clear_button = tk.Button(graph_canvas, text="Clear Graph", command=clear_graph)
        clear_button.pack(side=tk.BOTTOM, pady=5)
    else:
        # Limpiar solo las líneas y leyendas, pero mantener otros elementos como etiquetas
        for line in ax.get_lines():
            line.remove()
        ax.get_legend().remove() if ax.get_legend() else None
    
    # # Limpiar solo el gráfico, no destruir el widget
    # ax.clear()

    all_sorted_values = []
    all_years = []  # Agregado

    for country, gini_over_years in gini_dict.items():
        years = list(map(int, gini_over_years.keys()))
        values = list(gini_over_years.values())

        try:
            # Asegurarse de que todos los valores sean numéricos y graficables
            if not all(isinstance(v, (int, float)) for v in values):
                raise ValueError("Algunos valores no son numéricos o graficables")
            
            # Verificar que haya al menos 2 puntos de datos para graficar
            if len(years) < 2:
                del gini_dict[country]
                print(f"Removed {country} from gini_dict: Insufficient data (less than 2 points).")
                continue
            
            sorted_years, sorted_values = zip(*sorted(zip(years, values)))
            if sorted_years and sorted_values:  # Asegurarse de que haya datos válidos
                ax.plot(sorted_years, sorted_values, label=country)
                all_sorted_values.extend(sorted_values)
                all_years.extend(sorted_years)
            else:
                # Si no hay datos válidos, eliminamos el país de gini_dict
                del gini_dict[country]
                print(f"Removed {country} from gini_dict due to no valid data after processing.")
        except (ValueError, TypeError) as e:
            # Si falla el procesamiento, eliminamos el país de gini_dict
            del gini_dict[country]
            print(f"Removed {country} from gini_dict due to error: {e}")

    if all_sorted_values and all_years:  # Solo si hay datos
        min_value = int(min(all_sorted_values))
        max_value = int(max(all_sorted_values))
        ax.set_yticks(range(min_value, max_value + 1, 1))
        ax.set_xticks(range(min(all_years), max(all_years) + 1, 1))
    else:
        ax.set_xlabel('Year')
        ax.set_ylabel('GINI Index')
        ax.set_title('GINI Index Over Years')
        ax.grid(True)
        canvas.draw()
        return
    
    # Configurar etiquetas y leyenda (se recrean para reflejar todos los países)
    ax.set_xlabel('Year')
    ax.set_ylabel('GINI Index')
    ax.set_title('GINI Index Over Years')
    ax.legend()
    ax.grid(True)

    # Redibujar sin destruir
    canvas.draw()