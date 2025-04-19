import pytest
from unittest.mock import patch, Mock, MagicMock
from debug.debug import get_flag_image, flag_cache, load_countries_from_github, choose_backend
from debug.debug import init_library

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
