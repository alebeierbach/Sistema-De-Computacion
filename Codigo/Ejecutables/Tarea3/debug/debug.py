# debug/debug.py

from PIL import Image, ImageTk
import requests
from io import BytesIO

# Cache: Diccionario global para almacenar las imágenes de las banderas que ya han sido descargadas.
flag_cache = {}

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
