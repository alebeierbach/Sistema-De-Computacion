import sys
import os

# Añadir el directorio raíz del proyecto al PYTHONPATH
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
import requests
from unittest.mock import patch, Mock, MagicMock
from debug.debug import get_flag_image, flag_cache, load_countries_from_github, choose_backend
from debug.debug import init_library
from debug.debug import _gini_manipulation, get_gini, clear_graph, plot_graph

@patch("debug.debug.ImageTk.PhotoImage")
@patch("debug.debug.Image.open")
@patch("debug.debug.requests.get")
def test_get_flag_image(mock_get, mock_open, mock_photoimage):
    """
    Test básico para la función get_flag_image cuando obtiene la bandera correctamente.
    """
    # Setup
    mock_response = Mock()
    mock_response.content = b"fake_image_bytes"
    mock_get.return_value = mock_response

    mock_img = Mock()
    mock_open.return_value = mock_img
    mock_photoimage.return_value = "fake_flag_image"

    alpha2 = "US"
    flag = get_flag_image(alpha2)

    # Asegurarse de que la bandera sea la imagen falsa.
    assert flag == "fake_flag_image"
    
    # Verificar que el código de país haya sido almacenado en el cache.
    assert alpha2 in flag_cache


@patch("debug.debug.ImageTk.PhotoImage")
@patch("debug.debug.Image.open")
@patch("debug.debug.requests.get")
def test_get_flag_image_from_cache(mock_get, mock_open, mock_photoimage):
    """
    Verifica que si la bandera ya está en el cache, se devuelva desde ahí y no se haga una nueva solicitud.
    """
    # Simulamos que la bandera ya está en el cache.
    flag_cache["US"] = "cached_flag_image"

    # Llamamos a la función para obtener la bandera.
    alpha2 = "US"
    flag = get_flag_image(alpha2)

    # Asegurarnos de que la bandera venga del cache.
    assert flag == "cached_flag_image"
    
    # Verificar que no se hizo la solicitud HTTP.
    mock_get.assert_not_called()


@patch("debug.debug.ImageTk.PhotoImage")
@patch("debug.debug.Image.open")
@patch("debug.debug.requests.get")
def test_get_flag_image_request_error(mock_get, mock_open, mock_photoimage):
    """
    Verifica que si la solicitud falla, la función devuelva None.
    """
    # Limpiamos el cache antes de empezar la prueba
    flag_cache.clear()

    # Simulamos un error en la solicitud HTTP.
    mock_get.side_effect = Exception("Error en la conexión")
    
    alpha2 = "US"
    flag = get_flag_image(alpha2)

    # Asegurarnos de que la función devuelva None cuando ocurra un error.
    assert flag is None


@patch("debug.debug.ImageTk.PhotoImage")
@patch("debug.debug.Image.open")
@patch("debug.debug.requests.get")
def test_get_flag_image_invalid_country(mock_get, mock_open, mock_photoimage):
    """
    Verifica que si se pasa un código de país inválido, la función devuelva None.
    """
    # Limpiamos el cache antes de empezar la prueba
    flag_cache.clear()

    # Simulamos que la respuesta para un país inválido no tiene contenido de imagen.
    mock_response = Mock()
    mock_response.content = b""  # Sin imagen
    mock_get.return_value = mock_response
    
    # Hacemos que PhotoImage devuelva None si la respuesta está vacía
    mock_photoimage.return_value = None
    
    alpha2 = "ZZ"  # Código de país no válido
    flag = get_flag_image(alpha2)
    
    # Asegurarse de que la función devuelva None si el país no es válido.
    assert flag is None

@patch("debug.debug.requests.get")
def test_load_countries_success(mock_get):
    """
    Simula una respuesta exitosa de la API de países.
    """
    mock_response = Mock()
    mock_response.json.return_value = [
        {"alpha2": "us", "alpha3": "usa", "name": "United States"},
        {"alpha2": "ar", "alpha3": "arg", "name": "Argentina"}
    ]
    mock_response.raise_for_status = Mock()
    mock_get.return_value = mock_response

    countries = load_countries_from_github()

    assert len(countries) == 2
    assert countries[0]["alpha2"] == "US"
    assert countries[0]["name"] == "United States"
    assert countries[0]["flag"] is None

@patch("debug.debug.requests.get")
def test_load_countries_error(mock_get):
    """
    Simula un fallo en la solicitud (por ejemplo, sin conexión).
    """
    mock_get.side_effect = Exception("Falla de conexión")

    countries = load_countries_from_github()
    assert countries == []

@patch("debug.debug.tk.Tk")
@patch("debug.debug.tk.Button")
@patch("debug.debug.tk.Label")
def test_choose_backend_asm(mock_label, mock_button, mock_tk):
    """
    Simula que el usuario presiona el botón "ASM".
    Evita que se abra una ventana real.
    """
    # Mock de la ventana
    mock_window = MagicMock()
    mock_tk.return_value = mock_window

    # Simular que se presiona el botón ASM (simula set_backend("asm"))
    def button_side_effect(*args, **kwargs):
        btn_mock = MagicMock()
        if kwargs.get("text") == "ASM":
            kwargs["command"]()  # Simulamos que se clickea automáticamente
        return btn_mock

    # Hacemos que Button ejecute el comando automáticamente
    mock_button.side_effect = button_side_effect

    backend = choose_backend()

    assert backend == "asm"
    mock_window.destroy.assert_called_once()

@patch("debug.debug.tk.Tk")
@patch("debug.debug.tk.Button")
@patch("debug.debug.tk.Label")
def test_choose_backend_c(mock_label, mock_button, mock_tk):
    """
    Test para simular que el usuario elige "C" en la ventana
    """
    # Mock de la ventana
    mock_window = MagicMock()
    mock_tk.return_value = mock_window

    # Simular que se presiona el botón C (simula set_backend("c"))
    def button_side_effect(*args, **kwargs):
        btn_mock = MagicMock()
        if kwargs.get("text") == "C":
            kwargs["command"]()
        return btn_mock

    mock_button.side_effect = button_side_effect

    backend = choose_backend()

    assert backend == "c"
    mock_window.destroy.assert_called_once()

@patch("debug.debug.ctypes.CDLL")
@patch("debug.debug.choose_backend")
def test_init_library_backend_c(mock_choose_backend, mock_cdll):
    """
    Simula que el usuario elige el backend "c" y verifica que la función gini_function 
    quede apuntando a libgini._gini_manipulation_C.
    """
    from debug import debug

    mock_choose_backend.return_value = "c"

    # Crear un mock de la librería con funciones simuladas
    mock_lib = MagicMock()
    mock_cdll.return_value = mock_lib

    debug.init_library()

    # Verificamos que gini_function haya sido seteada a la función en C
    assert debug.gini_function == mock_lib._gini_manipulation_C

@patch("debug.debug.ctypes.CDLL")
@patch("debug.debug.choose_backend")
def test_init_library_backend_asm(mock_choose_backend, mock_cdll):
    """
    Simula que el usuario elige "asm" y comprueba que gini_function se asigne a libgini._gini_manipulation_asm.
    """
    from debug import debug

    mock_choose_backend.return_value = "asm"

    mock_lib = MagicMock()
    mock_cdll.return_value = mock_lib
    debug.init_library()

    init_library()

    assert debug.gini_function == mock_lib._gini_manipulation_asm

@patch("debug.debug.ctypes.CDLL")
@patch("debug.debug.choose_backend")
def test_init_library_invalid_backend(mock_choose_backend, mock_cdll):
    """
    Simula una elección inválida (por ejemplo "python") y verifica que se dispare 
    un RuntimeError con el mensaje esperado.
    """
    mock_choose_backend.return_value = "python"  # Valor inválido

    mock_cdll.return_value = MagicMock()

    with pytest.raises(RuntimeError, match="No se seleccionó ningún backend"):
        init_library()

def test__gini_manipulation_calls_gini_function():
    from debug import debug

    # Creamos un mock que reemplaza gini_function
    mock_func = MagicMock(return_value=42)

    # Lo inyectamos como si fuera la función real
    debug.gini_function = mock_func

    # Llamamos a la función que queremos testear
    result = _gini_manipulation(3.14)

    # Verificamos que haya sido llamada con el parámetro correcto
    mock_func.assert_called_once_with(3.14)

    # Verificamos que haya devuelto el valor esperado
    assert result == 42

# Test para verificar el funcionamiento de get_gini cuando todo está bien
@patch("requests.get")
@patch("debug.debug._gini_manipulation")
def test_get_gini_valid_response(mock_gini_manipulation, mock_requests):
    """
    Simula una respuesta válida de la API del Banco Mundial y verifica que los valores
    del índice de Gini sean procesados correctamente.
    """
    # Datos simulados para la respuesta de la API
    mock_api_response = {
        "page": 1,
        "pages": 1,
        "per_page": 50,
        "total": 1,
        "source": {"id": 2, "value": "World Development Indicators"},
        "data": [
            {"id": "SI.POV.GINI", "value": 32.1, "date": "2011"},
            {"id": "SI.POV.GINI", "value": 33.4, "date": "2012"},
            {"id": "SI.POV.GINI", "value": 30.9, "date": "2013"},
        ]
    }

    # Simulamos que la API responde con un status 200 y los datos proporcionados
    mock_requests.return_value.status_code = 200
    mock_requests.return_value.json.return_value = [None, mock_api_response["data"]]

    # Simulamos el comportamiento de _gini_manipulation
    mock_gini_manipulation.return_value = 100

    # Llamamos a la función
    country_code = "USA"
    result = get_gini(country_code)

    # Verificamos que la manipulación de valores haya ocurrido correctamente
    mock_gini_manipulation.assert_any_call(32.1)  # Comprobamos que fue llamada con 32.1
    mock_gini_manipulation.assert_any_call(33.4)  # Comprobamos que fue llamada con 33.4
    mock_gini_manipulation.assert_any_call(30.9)  # Comprobamos que fue llamada con 30.9

    assert result == {
        "2011": 100,
        "2012": 100,
        "2013": 100
    }

# Test para verificar que get_gini maneja errores al hacer la solicitud HTTP
@patch("requests.get")
def test_get_gini_request_error(mock_requests):
    """
    Simula un error en la solicitud HTTP (por ejemplo, un error de conexión)
    y verifica que get_gini maneje el error correctamente.
    """
    # Simulamos que la solicitud da un error de conexión
    mock_requests.side_effect = requests.RequestException("Error de conexión")

    result = get_gini("USA")

    # Verificamos que el resultado sea None cuando hay un error
    assert result is None

# Test para verificar que get_gini maneja datos inválidos correctamente
@patch("requests.get")
@patch("debug.debug._gini_manipulation")
def test_get_gini_invalid_data(mock_gini_manipulation, mock_requests):
    """
    Simula que la API devuelve datos inválidos (por ejemplo, valores no numéricos)
    y verifica que get_gini maneje estos casos correctamente.
    """
    # Datos simulados con un valor no numérico
    mock_api_response = {
        "page": 1,
        "pages": 1,
        "per_page": 50,
        "total": 1,
        "source": {"id": 2, "value": "World Development Indicators"},
        "data": [
            {"id": "SI.POV.GINI", "value": "Invalid", "date": "2011"},
            {"id": "SI.POV.GINI", "value": 35.4, "date": "2012"},
        ]
    }

    # Simulamos que la API responde con datos que tienen un valor no numérico
    mock_requests.return_value.status_code = 200
    mock_requests.return_value.json.return_value = [None, mock_api_response["data"]]

    # Simulamos el comportamiento de _gini_manipulation
    mock_gini_manipulation.return_value = 100

    # Llamamos a la función
    country_code = "USA"
    result = get_gini(country_code)

    # Verificamos que el valor no numérico haya sido ignorado y solo el valor válido fue procesado
    mock_gini_manipulation.assert_called_with(35.4)
    assert result == {"2012": 100}

# Test para clear_graph
@patch("debug.debug.canvas")
@patch("debug.debug.ax")
def test_clear_graph(mock_ax, mock_canvas):
    """
    Test unitario para la función clear_graph.
    Verifica que al llamar a clear_graph(), se limpie el gráfico actual correctamente
    y se vuelvan a configurar las etiquetas, el título y la grilla.
    También se asegura de que el canvas se redibuje al final.
    """
    
    clear_graph() # Llamar a la función

    # Verificar que se hayan llamado los métodos esperados
    mock_ax.clear.assert_called_once()
    mock_ax.set_xlabel.assert_called_with('Year')
    mock_ax.set_ylabel.assert_called_with('GINI Index')
    mock_ax.set_title.assert_called_with('GINI Index Over Years')
    mock_ax.grid.assert_called_once()
    mock_canvas.draw.assert_called_once()

# Test para plot_graph
@patch("debug.debug.gini_dict", {
    'USA': {'2011': 32.1, '2012': 33.4, '2013': 30.9},
    'CAN': {'2011': 29.5, '2012': 30.0, '2013': 28.5}
})
@patch("debug.debug.canvas")
@patch("debug.debug.graph_window", None)
@patch("debug.debug.tk.Toplevel")
@patch("debug.debug.tk.Frame")
@patch("debug.debug.tk.Button")
@patch("debug.debug.FigureCanvasTkAgg")
@patch("debug.debug.plt.subplots")  # 👈 clave
def test_plot_graph(mock_subplots, mock_FigureCanvasTkAgg, mock_Button, mock_Frame, mock_Toplevel, mock_canvas):
    """
    Test unitario para la función plot_graph.
    Simula un entorno de interfaz gráfica usando mocks para evitar crear ventanas reales.
    Inyecta datos ficticios de GINI para dos países (USA y CAN) y verifica que:
    - La función cree el gráfico llamando a subplots() y trace líneas con los datos ordenados.
    - Se llame a plot() con los valores correctos para cada país.
    - El canvas se redibuje al final con draw().
    También se asegura que todos los elementos de la UI (ventana, frame, botón) sean creados correctamente.
    """
    fig_mock = MagicMock()
    ax_mock = MagicMock()
    mock_subplots.return_value = (fig_mock, ax_mock)  # 👈 intercepta subplots y devuelve tu mock

    canvas_instance = MagicMock()
    canvas_instance.get_tk_widget.return_value = MagicMock()
    mock_FigureCanvasTkAgg.return_value = canvas_instance

    # Llamar a la función
    from debug.debug import plot_graph
    plot_graph()

    # Verificaciones
    ax_mock.plot.assert_any_call((2011, 2012, 2013), (32.1, 33.4, 30.9), label='USA')
    ax_mock.plot.assert_any_call((2011, 2012, 2013), (29.5, 30.0, 28.5), label='CAN')
    canvas_instance.draw.assert_called()