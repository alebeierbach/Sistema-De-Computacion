/**
 * Código que permite modificar dinámicamente la frecuencia del clock de la CPU, y luego
 * definimos una cantidad de iteraciones para demore cierto tiempo en procesar una tarea de manera secuencial 
 * en un solo Core y podamos apreciar el menor tiempo de ejecución al aumentar la frecuencia del clock.
 */
#include <stdio.h>
#include <inttypes.h>
#include <string.h>
#include "esp_system.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "esp_task_wdt.h"
#include "esp_pm.h"
#include "esp_vfs_dev.h"
#include "esp_private/esp_clk.h"
#include "driver/uart.h"

static const char *TAG = "CPU_LOAD";

// Initialize standard input/output for USB connection
void init_stdio() {
    // Redirect stdin, stdout, and stderr to the USB serial interface
    uart_driver_install(UART_NUM_0, 256, 0, 0, NULL, 0);
    esp_vfs_dev_uart_use_driver(UART_NUM_0);  // Use non-blocking mode for UART
}

// Clear input buffer
void clear_input_buffer() {
    char c;
    while ((c = getchar()) != '\n' && c != EOF);
}

// Function to get user input with validation
uint32_t get_user_input(const char* prompt) {
    clear_input_buffer();  // Limpiar el buffer antes de leer
    char input[20] = {0};
    while (1) {
        printf("%s", prompt);
        fflush(stdout);

        if (fgets(input, sizeof(input), stdin) == NULL) {
            printf("Error leyendo entrada. Intente nuevamente.\n");
            clear_input_buffer();  // Limpiar el buffer antes de leer
            continue;
        }

        size_t len = strlen(input);
        if (len > 0 && input[len - 1] == '\n') {
            input[len - 1] = '\0';
        }

        uint32_t value = atoi(input);
        if (value > 0) {
            return value;
        }

        printf("Entrada invalida. Por favor, ingrese un numero valido.\n");
        clear_input_buffer();  // Limpiar el buffer antes de leer
    }
}

// Configure CPU frequency
void config_frequency(uint32_t freq_mhz) {
    esp_pm_config_t pm_config = {
        .max_freq_mhz = freq_mhz,
        .min_freq_mhz = freq_mhz,  // Same as max to lock frequency
        .light_sleep_enable = false
    };
    ESP_ERROR_CHECK(esp_pm_configure(&pm_config));

    vTaskDelay(pdMS_TO_TICKS(100)); // Allow frequency change to stabilize
    ESP_LOGI(TAG, "Frecuencia configurada: %"PRIu32" MHz", (uint32_t)(esp_clk_cpu_freq() / 1000000));
}

// Busy delay function
void busy_delay(uint32_t iterations) {
    for (volatile uint32_t i = 0; i < iterations; i++) {
        __asm__ volatile ("nop");
    }
}

void configure_task_wdt() {
    // Desinicializar el Task Watchdog Timer
    esp_err_t err = esp_task_wdt_deinit();
    if (err != ESP_OK) {
        printf("Error al desinicializar el Task Watchdog Timer: %s\n", esp_err_to_name(err));
    } else {
        printf("Task Watchdog Timer desinicializado correctamente.\n");
    }

    // Configurar el Task Watchdog Timer con un timeout de 30 segundos
    esp_task_wdt_config_t config = {
        .timeout_ms = 30000,                      // Timeout de 30 segundos (30,000 ms)
        .idle_core_mask = (1 << 0),   // Monitorear las tareas IDLE de Core 0
        .trigger_panic = true                    // Habilitar modo pánico (reinicio automático)
    };

    // Inicializar el TWDT con la configuración
    err = esp_task_wdt_init(&config);
    if (err != ESP_OK) {
        printf("Error al inicializar el Task Watchdog Timer: %s\n", esp_err_to_name(err));
    } else {
        printf("Task Watchdog Timer reinicializado con timeout de %"PRIu32" ms.\n", config.timeout_ms);
    }
}

// Main application
void app_main(void) {
    init_stdio();  // Inicializar stdio para USB

    configure_task_wdt();  // Configurar el TWDT con un timeout de 30 segundos

    while (1) {
        printf("\n\n=== Menu de Configuracion ===\n");
        printf("1. Cambiar frecuencia del CPU\n");
        printf("2. Ejecutar prueba de rendimiento\n");
        printf("3. Salir\n");

        clear_input_buffer();  // Limpiar el buffer antes de leer
        uint32_t option = get_user_input("Seleccione una opcion: ");

        switch (option) {
            case 1: {
                printf("\nSeleccionar frecuencia del CPU:\n");
                printf("1. 80 MHz\n");
                printf("2. 160 MHz\n");
                printf("3. 240 MHz\n");
                
                clear_input_buffer();  // Limpiar el buffer antes de leer
                uint32_t freq_option = get_user_input("Opcion: ");
                uint32_t freq_mhz = 80;

                switch (freq_option) {
                    case 1: freq_mhz = 80; break;
                    case 2: freq_mhz = 160; break;
                    case 3: freq_mhz = 240; break;
                    default:
                        printf("\nOpcion invalida, usando 80 MHz por defecto.\n");
                        freq_mhz = 80;
                }

                config_frequency(freq_mhz);
                break;
            }

            case 2: {
                clear_input_buffer();  // Limpiar el buffer antes de leer
                uint32_t iterations = get_user_input("\nIngrese el numero de iteraciones (recomendado > 1,000,000): ");
                if (iterations == 0) {
                    printf("\nError: Iteraciones no pueden ser 0. Usando 1,000,000\n");
                    iterations = 10000000;
                }

                int64_t start = esp_timer_get_time();
                busy_delay(iterations);
                int64_t end = esp_timer_get_time();

                double seconds = (end - start) / 1e6;
                printf("\nResultados:\n");
                printf("Frecuencia configurada: %"PRIu32" MHz\n", (uint32_t)(esp_clk_cpu_freq() / 1000000));
                printf("Iteraciones: %"PRIu32"\n", iterations);
                printf("Tiempo: %.6f segundos\n", seconds);
                printf("Iteraciones/segundo: %.2f\n\n", iterations / seconds);

                printf("\n\n");
                break;
            }

            case 3: {
                printf("\nSaliendo del programa...\n");
                return;
            }

            default:
                printf("\nOpcion invalida. Intente nuevamente.\n");
        }
    }
}