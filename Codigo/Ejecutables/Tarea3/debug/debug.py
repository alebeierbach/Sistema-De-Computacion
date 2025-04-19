# debug/debug.py

from PIL import Image, ImageTk
import requests
from io import BytesIO

# Cache: Diccionario global para almacenar las imágenes de las banderas que ya han sido descargadas.
flag_cache = {}

# URL base para obtener las banderas
FLAGS_BASE_URL = "https://raw.githubusercontent.com/stefangabos/world_countries/master/data/flags/48x48/"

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