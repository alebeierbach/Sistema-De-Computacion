"""
Fecha: Saturday, April 19 2025

Descripción:
    Este script obtiene el índice GINI de los países seleccionados desde la API del Banco Mundial 
    y proporciona una interfaz gráfica de usuario para mostrar los datos. Utiliza una API local 
    para obtener la lista de países, y en caso de falla, recurre a un archivo JSON local como 
    fuente alternativa. Los datos del índice GINI son recuperados desde la API del Banco Mundial 
    (https://api.worldbank.org/v2/en/), se procesa mediante una función en lenguaje C, invocada desde Python,
    para aplicar manipulaciones con código ensamblador. El resultado final se muestra en la interfaz gráfica.

Fuente de datos:
    - World Bank API: https://api.worldbank.org/v2/en/
    - Countries JSON: https://github.com/stefangabos/world_countries/tree/master
"""
import ctypes
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt

import requests
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
from io import BytesIO

# --- Constantes para las URLs de GitHub ---
COUNTRIES_DATA_URL = "https://raw.githubusercontent.com/stefangabos/world_countries/master/data/countries/en/countries.json"
FLAGS_BASE_URL = "https://raw.githubusercontent.com/stefangabos/world_countries/master/data/flags/24x24/"

# --- Variables globales ---
libgini = None
gini_function = None
no_data_countries = set() # Agregar una lista global para rastrear países sin datos
gini_dict = {}
graph_window = None
graph_canvas = None
fig = None
ax = None
canvas = None
countries = []  # Lista de países cargada desde GitHub
selected_country = None
root = None  # Inicia con None, se definirá después cuando crees la ventana

# Cache
flag_cache = {}  # Diccionario global para almacenar las imágenes

def get_flag_image(alpha2):
    """Devuelve una imagen de la bandera a partir del código alpha2."""
    if alpha2 in flag_cache:
        return flag_cache[alpha2]

    flag_url = f"{FLAGS_BASE_URL}{alpha2.lower()}.png"
    try:
        response = requests.get(flag_url)
        img = Image.open(BytesIO(response.content)).resize((24, 24))
        flag = ImageTk.PhotoImage(img)
        flag_cache[alpha2] = flag
        return flag
    except Exception as e:
        print(f"Error cargando bandera para {alpha2}: {e}")
        return None

def load_countries_from_github():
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

            # Cargar bandera desde GitHub (24x24 PNG)
            # flag_url = f"{FLAGS_BASE_URL}{info['alpha2'].lower()}.png"
            # print(f"Intentando cargar bandera de {country['name']} desde: {flag_url}")
            # # Retrasar la carga de las banderas hasta que el root esté listo
            # if root:  # Comprobamos si root está definido
            #     try:
            #         flag_response = requests.get(flag_url)
            #         flag_response.raise_for_status()
            #         img = Image.open(BytesIO(flag_response.content)).resize((24, 24))
            #         country["flag"] = ImageTk.PhotoImage(img)
            #     except requests.exceptions.RequestException as e:
            #         print(f"No se pudo cargar la bandera de {country['name']}. Error de solicitud: {e}")
            #         country["flag"] = None
            #     except Exception as e:
            #         print(f"No se pudo cargar la bandera de {country['name']}. Error desconocido: {e}")
            #         country["flag"] = None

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
        gini_values = {
            entry['date']: _gini_manipulation(float(entry['value']))
            for entry in data[1] if entry.get('value') is not None
        }

        # Si después del filtrado no quedó nada, también lo tratamos como sin datos útiles
        if not gini_values:
            print(f"{country_code} no tiene datos disponibles para los años seleccionados.")
            return None

        return gini_values

    except (requests.RequestException, IndexError, ValueError) as e:
        print(f"Error fetching Gini index for {country_code}: {e}")
        return None  # Si algo falla, devuelve None

def calculate_gini():
    """
    Calcula el índice de Gini para los países seleccionados usando datos de la API del Banco Mundial 
    y almacena los resultados en el diccionario `gini_dict`.

    Esta función obtiene los valores del índice de Gini para cada país seleccionado desde la interfaz gráfica
    y los guarda en un diccionario. La selección de países está limitada a cinco, y la función maneja países
    sin datos disponibles, asegurando que solo se muestren aquellos con datos válidos.

    Returns:
        None: La función no devuelve ningún valor. Los resultados se almacenan en el diccionario global `gini_dict`.

    Raises:
        None: La función maneja errores internamente con mensajes de advertencia o información a través de la interfaz gráfica.

    Side effects:
        - Modifica el diccionario global `gini_dict`.
        - Modifica la lista global `no_data_countries` para incluir los países sin datos.
        - Muestra advertencias e información al usuario a través de cuadros de mensaje.
    """
    global gini_dict, no_data_countries

    selected_countries = listbox.curselection()
    
    if not selected_countries:
        messagebox.showwarning("Warning", "Please select at least one country.")
        return

    gini_dict.clear()  # Limpia el diccionario previo
    valid_countries = 0  # Contador para países con datos válidos

    for index in selected_countries:
        country = countries[index]
        country_name = country['name']

        # Si el país ya se sabe que no tiene datos, omitirlo sin mostrar mensaje
        if country_name in no_data_countries:
            continue

        gini_over_years = get_gini(country['alpha3'])
        if gini_over_years is not None and gini_over_years:  # Solo si hay datos válidos
            if valid_countries < 5:  # Asegura no superar el límite de 5 países con datos
                gini_dict[country_name] = gini_over_years
                valid_countries += 1
            else:
                messagebox.showwarning("Warning", f"Maximum 5 countries with available data reached. Skipping {country_name}.")
        else:
            # Agregar el país a la lista de no_data_countries y mostrar mensaje solo la primera vez
            no_data_countries.add(country_name)
            messagebox.showinfo("Info", f"No data available for {country_name}.")

    if not gini_dict:
        messagebox.showwarning("Warning", "No valid data available for selected countries.")
        return

    plot_graph()

    # global no_data_countries  # Usar la lista global
    # selected_countries = listbox.curselection()
    # if not selected_countries:
    #     messagebox.showwarning("Warning", "Please select at least one country.")
    #     return

    # gini_dict.clear()  # Limpia el diccionario previo
    # valid_countries = 0  # Contador para países con datos válidos

    # for index in selected_countries:
    #     country = countries[index]
    #     country_name = country['name']

    #     # Si el país ya se sabe que no tiene datos, omitirlo sin mostrar mensaje
    #     if country_name in no_data_countries:
    #         continue

    #     gini_over_years = get_gini(country['alpha3'])
    #     if gini_over_years is not None and gini_over_years:  # Solo si hay datos válidos
    #         if valid_countries < 5:  # Asegura no superar el límite de 5 países con datos
    #             gini_dict[country_name] = gini_over_years
    #             valid_countries += 1
    #         else:
    #             messagebox.showwarning("Warning", f"Maximum 5 countries with available data reached. Skipping {country_name}.")
    #     else:
    #         # Agregar el país a la lista de no_data_countries y mostrar mensaje solo la primera vez
    #         no_data_countries.add(country_name)
    #         messagebox.showinfo("Info", f"No data available for {country_name}.")

    # if not gini_dict:
    #     messagebox.showwarning("Warning", "No valid data available for selected countries.")
    #     return

    # plot_graph()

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

    # Limpiar solo el gráfico, no destruir el widget
    ax.clear()

    all_sorted_values = []
    all_years = []  # Agregado

    for country, gini_over_years in gini_dict.items():
        years = list(map(int, gini_over_years.keys()))
        values = list(gini_over_years.values())

        try:
            sorted_years, sorted_values = zip(*sorted(zip(years, values)))
        except ValueError:
            print(f"No data available for {country}")
            continue

        ax.plot(sorted_years, sorted_values, label=country)
        all_sorted_values.extend(sorted_values)
        all_years.extend(sorted_years)  # Agregado

    if all_sorted_values and all_years:  # Solo si hay datos
        min_value = int(min(all_sorted_values))
        max_value = int(max(all_sorted_values))
        ax.set_yticks(range(min_value, max_value + 1, 1))
        ax.set_xticks(range(min(all_years), max(all_years) + 1, 1))

    ax.set_xlabel('Year')
    ax.set_ylabel('GINI Index')
    ax.set_title('GINI Index Over Years')
    ax.legend()
    ax.grid(True)

    # Redibujar sin destruir
    canvas.draw()

def create_gui(countries):
    """
    Crea la interfaz gráfica de usuario (GUI) para seleccionar países y calcular el índice de Gini.

    Esta función crea una ventana con un cuadro de lista (Listbox) para que el usuario seleccione múltiples países
    y un botón para calcular el índice de Gini para los países seleccionados. Además, gestiona el diseño y disposición
    de los elementos en la ventana principal.

    La función también establece una acción para cuando se cierre la ventana de la aplicación, asegurando la correcta terminación.

    Returns:
        None: La función no devuelve ningún valor. Inicia el bucle de eventos de la interfaz gráfica.

    Side effects:
        - Crea la ventana principal (`root`), el cuadro de lista (`listbox`), y el botón (`button_calculate`).
        - Llama a `calculate_gini()` cuando el usuario presiona el botón "Get GINI".
        - Llama a `on_closing()` cuando el usuario cierra la ventana.
    """
    # global listbox, root, button_calculate

    # root = tk.Tk()
    # root.title("Country GINI Index Calculator")

    # # Frame for the search bar and listbox
    # listbox_frame = tk.Frame(root, padx=20, pady=20)
    # listbox_frame.pack(fill=tk.BOTH, expand=True)  # Fill entire space

    # listbox_font = ('Helvetica', 14, 'bold')  # Set the font family and size
    # listbox = tk.Listbox(listbox_frame, selectmode=tk.MULTIPLE, font=listbox_font)  # Apply font to listbox
    # for country in countries:
    #     listbox.insert(tk.END, country['name'])
    # listbox.pack(fill=tk.BOTH, expand=True)  # Fill entire space

    # # Create a button frame to ensure the button stays visible
    # button_frame = tk.Frame(root)
    # button_frame.pack(fill=tk.X)
    # button_calculate = tk.Button(button_frame, text="Get GINI", command=calculate_gini)
    # button_calculate.pack(side=tk.BOTTOM)

    # # Bind a function to the window close event to ensure proper termination
    # root.protocol("WM_DELETE_WINDOW", on_closing)

    # root.mainloop()
    # global listbox, root, button_calculate

    # root = tk.Tk()
    # root.title("Country GINI Index Calculator")

    # # Frame principal que contiene la lista y la bandera
    # main_frame = tk.Frame(root, padx=20, pady=20)
    # main_frame.pack(fill=tk.BOTH, expand=True)

    # # Frame para el Listbox (colgado de main_frame)
    # listbox_frame = tk.Frame(main_frame)
    # listbox_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    # listbox_font = ('Helvetica', 14, 'bold')
    # listbox = tk.Listbox(listbox_frame, selectmode=tk.MULTIPLE, font=listbox_font)
    # for country in countries:
    #     listbox.insert(tk.END, country['name'])
    # listbox.pack(fill=tk.BOTH, expand=True)

    # # Frame para la bandera (también colgado de main_frame)
    # flag_frame = tk.Frame(main_frame, padx=20)
    # flag_frame.pack(side=tk.RIGHT, fill=tk.Y)

    # flag_label = tk.Label(flag_frame)
    # flag_label.pack(pady=10)

    # # Mostrar la bandera al seleccionar un país
    # def on_country_select(event):
    #     selected_indices = listbox.curselection()
    #     if selected_indices:
    #         first_index = selected_indices[0]
    #         selected_country = countries[first_index]
    #         flag_image = selected_country.get("flag")
    #         if flag_image:
    #             flag_label.config(image=flag_image)
    #             flag_label.image = flag_image  # Evita que Python la elimine por recolección de basura

    # listbox.bind("<<ListboxSelect>>", on_country_select)

    # # Botón inferior
    # button_frame = tk.Frame(root)
    # button_frame.pack(fill=tk.X)
    # button_calculate = tk.Button(button_frame, text="Get GINI", command=calculate_gini)
    # button_calculate.pack(side=tk.BOTTOM)

    # root.protocol("WM_DELETE_WINDOW", on_closing)
    # root.mainloop()
    global listbox, root, button_calculate

    root = tk.Tk()
    root.title("Country GINI Index Calculator")

    # Cargamos las banderas ahora que root ya existe
    for country in countries:
        try:
            flag_url = f"{FLAGS_BASE_URL}{country['alpha2'].lower()}.png"
            response = requests.get(flag_url)
            response.raise_for_status()
            img = Image.open(BytesIO(response.content)).resize((24, 24))
            country["flag"] = ImageTk.PhotoImage(img)
        except Exception as e:
            print(f"No se pudo cargar la bandera de {country['name']}: {e}")
            country["flag"] = None

    # Frame principal que contiene la lista y la bandera
    main_frame = tk.Frame(root, padx=20, pady=20)
    main_frame.pack(fill=tk.BOTH, expand=True)

    # Frame para el Listbox (colgado de main_frame)
    listbox_frame = tk.Frame(main_frame)
    listbox_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    listbox_font = ('Helvetica', 14, 'bold')
    listbox = tk.Listbox(listbox_frame, selectmode=tk.MULTIPLE, font=listbox_font)
    for country in countries:
        listbox.insert(tk.END, country['name'])
    listbox.pack(fill=tk.BOTH, expand=True)

    # Frame para la bandera (también colgado de main_frame)
    flag_frame = tk.Frame(main_frame, padx=20)
    flag_frame.pack(side=tk.RIGHT, fill=tk.Y)

    flag_label = tk.Label(flag_frame)
    flag_label.pack(pady=10)

    # Mostrar la bandera al seleccionar un país
    def on_country_select(event):
        selected_indices = listbox.curselection()
        if selected_indices:
            first_index = selected_indices[0]
            selected_country = countries[first_index]
            flag_image = selected_country.get("flag")
            if flag_image:
                flag_label.config(image=flag_image)
                flag_label.image = flag_image

    listbox.bind("<<ListboxSelect>>", on_country_select)

    # Botón inferior
    button_frame = tk.Frame(root)
    button_frame.pack(fill=tk.X)
    button_calculate = tk.Button(button_frame, text="Get GINI", command=calculate_gini)
    button_calculate.pack(side=tk.BOTTOM)

    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()


def on_closing():
    """
    Maneja el evento de cierre de la ventana de Tkinter.

    Esta función se llama cuando el usuario cierra la ventana principal de la interfaz gráfica. 
    Destruye la ventana de Tkinter, cierra todas las figuras de matplotlib y finaliza el bucle principal de Tkinter,
    permitiendo que el script termine de manera ordenada.

    Returns:
        None: La función no devuelve ningún valor. Realiza tareas de limpieza y termina el bucle de la interfaz.

    Side effects:
        - Destruye la ventana de Tkinter (`root`).
        - Cierra todas las figuras de matplotlib.
        - Termina el bucle principal de la interfaz gráfica (`root.quit()`).
    """
    root.destroy()
    plt.close('all')
    root.quit()

def get_countries_from_api():
    """
    Obtiene la lista de países desde una API local.

    Esta función realiza una solicitud HTTP GET a un servidor local para obtener la lista de países. 
    Si la solicitud es exitosa, devuelve la respuesta en formato JSON. En caso de error, captura la excepción 
    y muestra un mensaje de error, retornando una lista vacía.

    Returns:
        list: Una lista de países en formato JSON, o una lista vacía si ocurre un error.

    Raises:
        requests.RequestException: Si ocurre un error durante la solicitud HTTP.
    """
    try:
        response = requests.get("http://127.0.0.1:5000/paises")
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        print(f"Error fetching countries: {e}")
        return []

if __name__ == "__main__":
    gini_dict = {}
    graph_window = None
    graph_canvas = None
    fig = None
    ax = None
    canvas = None

    countries = load_countries_from_github()

    if not countries:
        messagebox.showerror("Error", "No se pudieron cargar los países.")
    else:
        init_library()
        create_gui(countries)

    