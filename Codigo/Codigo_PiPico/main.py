# Código cargado en Rasberry Pi Pico usando Thonny

from machine import ADC, Pin
import time

adc0 = ADC(26)  # Señal 1
adc1 = ADC(27)  # Señal 2

seleccion = 0  # 0 para señal 1, 1 para señal 2

def leer_adc():
    if seleccion == 0:
        return adc0.read_u16()
    else:
        return adc1.read_u16()

def procesar_comando(cmd):
    global seleccion
    if cmd.strip() == 's1':
        seleccion = 0
        print("Canal cambiado a señal 1")
    elif cmd.strip() == 's2':
        seleccion = 1
        print("Canal cambiado a señal 2")
    elif cmd.strip() == 'reset':
        print("Reset solicitado (no hay buffer local)")
    else:
        print("Comando desconocido")

while True:
    # Revisar si hay comandos desde el USB-serial
    try:
        import sys
        if sys.stdin in select.select([sys.stdin], [], [], 0)[0]:
            cmd = sys.stdin.readline()
            procesar_comando(cmd)
    except:
        pass

    valor = leer_adc()
    print(valor)
    time.sleep(0.0005)