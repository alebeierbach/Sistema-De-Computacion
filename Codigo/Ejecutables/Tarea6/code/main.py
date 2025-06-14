import serial
import tkinter as tk
from tkinter import ttk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import threading
import time

# Configuración serial
ser = serial.Serial('/dev/ttyACM0', 115200, timeout=1)
time.sleep(2)  # Espera para que la Pico reinicie

canal_actual = 's1'
ser.write(b's1\n')

tiempos = []
valores = []
inicio = time.time()
graficar = True

VENTANA_TIEMPO = 5  # Ventana deslizante de 5 segundos
RESOLUCION_ADC = 4095  # Ajustar a 1023 si tu ADC es de 10 bits

# Función que actualiza el gráfico
def actualizar_grafico():
    global inicio
    while graficar:
        try:
            linea = ser.readline().decode().strip()
            if linea.isdigit():
                valor = int(linea)
                t = time.time() - inicio
                voltaje = (valor / RESOLUCION_ADC) * 40.0 - 20.0  # Normalizado a ±20V

                tiempos.append(t)
                valores.append(voltaje)

                # Limitar datos a ventana de tiempo fija
                while tiempos and (t - tiempos[0]) > VENTANA_TIEMPO:
                    tiempos.pop(0)
                    valores.pop(0)

                ax.clear()
                ax.plot(tiempos, valores, label=f"Señal {canal_actual[-1]}")
                ax.set_xlabel("Tiempo [s]")
                ax.set_ylabel("Tensión [V]")
                ax.set_title(f"Medición de {canal_actual}")
                ax.set_ylim(-21, 21)  # Rango fijo de ±20V
                ax.legend()
                canvas.draw()
        except Exception as e:
            print("Error:", e)
        time.sleep(0.01)  # Refresco más rápido para fluidez

# Función para cambiar la señal
def cambiar_senal(nueva_senal):
    global canal_actual, tiempos, valores, inicio
    canal_actual = nueva_senal
    tiempos = []
    valores = []
    inicio = time.time()
    ser.write(nueva_senal.encode() + b'\n')

# GUI con tkinter
ventana = tk.Tk()
ventana.title("Visualizador de señales desde la Raspberry Pi Pico")

frame_botones = ttk.Frame(ventana)
frame_botones.pack(pady=10)

btn_s1 = ttk.Button(frame_botones, text="Mostrar Señal 1", command=lambda: cambiar_senal('s1'))
btn_s1.grid(row=0, column=0, padx=10)

btn_s2 = ttk.Button(frame_botones, text="Mostrar Señal 2", command=lambda: cambiar_senal('s2'))
btn_s2.grid(row=0, column=1, padx=10)

# Área de gráfico
fig, ax = plt.subplots(figsize=(6, 4))
canvas = FigureCanvasTkAgg(fig, master=ventana)
canvas.get_tk_widget().pack()

# Hilo de graficación
hilo = threading.Thread(target=actualizar_grafico, daemon=True)
hilo.start()

# Cerrar bien
def cerrar():
    global graficar
    graficar = False
    ser.close()
    ventana.destroy()

ventana.protocol("WM_DELETE_WINDOW", cerrar)
ventana.mainloop()
