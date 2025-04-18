# ------------------------------------------------------------------------------------------------------------------
# Archivo: main.py
#
# Autores:  
#           Arrieta, Gabriel
#           Beierbach, Alejandro
#           Mugni, Juan Mauricio
#
# Fecha: Friday, April 04 2025
#
# Descripción:
#   
# Este script obtiene el índice GINI de los países seleccionados y proporciona una interfaz gráfica 
# de usuario para mostrar los datos.
# Una vez obtenido el índice GINI, se llama a una función C desde este script de Python para procesar 
# los datos con ensamblador y el valor final se devuelve a la interfaz gráfica de usuario.
#
# Fuente de datos: 
# - World Bank API: https://api.worldbank.org/v2/en/
# - Countries JSON: https://github.com/stefangabos/world_countries/tree/master
# ------------------------------------------------------------------------------------------------------------------

import json
import requests
import ctypes

import tkinter as tk
from tkinter import messagebox, simpledialog
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt

libgini = None
gini_function = None

def choose_backend():
    def set_backend(choice):
        nonlocal selected_backend
        selected_backend = choice
        backend_window.destroy()

    selected_backend = None
    backend_window = tk.Tk()
    backend_window.title("Seleccionar backend")

    label = tk.Label(backend_window, text="¿Con qué backend querés ejecutar?")
    label.pack(padx=20, pady=10)

    btn_asm = tk.Button(backend_window, text="ASM", width=15, command=lambda: set_backend("asm"))
    btn_asm.pack(pady=5)

    btn_c = tk.Button(backend_window, text="C", width=15, command=lambda: set_backend("c"))
    btn_c.pack(pady=5)

    backend_window.mainloop()
    return selected_backend

def init_library():
    global libgini, gini_function

    lib_path = "../include/libgini_asm.so"  # La misma lib contiene ambas funciones
    libgini = ctypes.CDLL(lib_path)

    libgini._gini_manipulation_asm.argtypes = [ctypes.c_float]
    libgini._gini_manipulation_asm.restype = ctypes.c_int

    libgini._gini_manipulation_C.argtypes = [ctypes.c_float]
    libgini._gini_manipulation_C.restype = ctypes.c_int

    backend = choose_backend()
    if backend == "c":
        gini_function = libgini._gini_manipulation_C
    else:
        gini_function = libgini._gini_manipulation_asm
# @brief Manipulates the Gini index from a C function
#
# @paran:
#     num (float): The Gini index value.
# @return:
#     int: The manipulated Gini index value.
def _gini_manipulation(num):
    return gini_function(num)

# @brief Retrieves the Gini index value for a given country code.
#
# @param:
#     country_code (str): The alpha-3 country code.
# @return:
#     float or None: The Gini index value if available, None otherwise.
def get_gini(country_code):
    try:
        url = f"https://api.worldbank.org/v2/en/country/{country_code}/indicator/SI.POV.GINI?format=json&date=2011:2020&per_page=32500&page=1"
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()

        gini_values = {
            entry['date']: _gini_manipulation(float(entry['value']))
            for entry in data[1] if entry.get('value') is not None
        }

        return gini_values
    except (requests.RequestException, IndexError, ValueError) as e:
        print(f"Error fetching Gini index for {country_code}: {e}")
        return None


# @brief Calculate the Gini index for the selected countries.
# 
# @param: None
# @returns: None
#
# This function retrieves the Gini index values for each selected country and stores 
# them in the 'gini_dict' dictionary.
# It ensures that at least one country is selected from the listbox and limits the 
# selection to five countries.
def calculate_gini():
    selected_countries = listbox.curselection()
    if not selected_countries:
        messagebox.showwarning("Warning", "Please select at least one country.")
        return

    if len(selected_countries) > 5:
        messagebox.showwarning("Warning", "You can select up to 5 countries.")
        return

    gini_dict.clear()
    for index in selected_countries:
        country = countries[index]
        gini_over_years = get_gini(country['alpha3'])
        if gini_over_years is not None:
            gini_dict[country['name']] = gini_over_years
        else:
            gini_dict[country['name']] = {}

    plot_graph()

# @brief Plot the Gini index values over the years for selected countries.
#
# @param None
# @returns None
#
# This function plots the Gini index values over the years for each selected country.
# It retrieves Gini index data from the 'gini_dict' dictionary and plots them on a single graph.
# The function sets the Y-axis ticks to integer values separated by one.
def plot_graph():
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

    if all_sorted_values:
        min_value = int(min(all_sorted_values))
        max_value = int(max(all_sorted_values))
        ax.set_yticks(range(min_value, max_value + 1, 1))
        ax.set_xticks(range(min(years), max(years) + 1, 1))

    ax.set_xlabel('Year')
    ax.set_ylabel('GINI Index')
    ax.set_title('GINI Index Over Years')
    ax.legend()
    ax.grid(True)

    # Redibujar sin destruir
    canvas.draw()



# @brief Create the graphical user interface (GUI) for the GINI index calculator.
#
# @param None
# @returns None
#
# This function creates the GUI window using Tkinter.
# It includes a listbox to display selectable countries, a "Get GINI" button to trigger 
# the calculation, and handles the window close event to ensure proper termination.
def create_gui():
    global listbox, root, button_calculate

    root = tk.Tk()
    root.title("Country GINI Index Calculator")

    # Add margin and padding to the listbox
    listbox_frame = tk.Frame(root, padx=20, pady=20)
    listbox_frame.pack(fill=tk.BOTH, expand=True)  # Fill entire space
    listbox_font = ('Helvetica', 14, 'bold')  # Set the font family and size
    listbox = tk.Listbox(listbox_frame, selectmode=tk.MULTIPLE, font=listbox_font)  # Apply font to listbox
    for country in countries:
        listbox.insert(tk.END, country['name'])
    listbox.pack(fill=tk.BOTH, expand=True)  # Fill entire space

    # Create a button frame to ensure the button stays visible
    button_frame = tk.Frame(root)
    button_frame.pack(fill=tk.X)
    button_calculate = tk.Button(button_frame, text="Get GINI", command=calculate_gini)
    button_calculate.pack(side=tk.BOTTOM)

    # Bind a function to the window close event to ensure proper termination
    root.protocol("WM_DELETE_WINDOW", on_closing)

    root.mainloop()



# @brief Handle the window closing event.
#
# @param None
# @returns None
#
# This function is called when the user closes the Tkinter window.
# It destroys the Tkinter window, closes all matplotlib figures, and quits the Tkinter main loop, 
# allowing the script to exit gracefully.
def on_closing():
    root.destroy()
    plt.close('all')
    root.quit()


if __name__ == "__main__":
    gini_dict = {}
    graph_window = None
    graph_canvas = None
    fig = None
    ax = None
    canvas = None

    # Load country list from JSON file
    # The JSON file contains a list of country names and alpha-3 codes
    with open("../data/countries.json") as json_file:
        countries = json.load(json_file)
    
    init_library()
    create_gui()