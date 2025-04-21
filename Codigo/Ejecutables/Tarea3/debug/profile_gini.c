/**
 * Este programa nos permite hacer profiling específicamente de las funciones en C y Assembler.
 * Aisladas del resto del código Python o de la red
 */
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

// Declaraciones externas de las funciones
extern int _gini_manipulation_C(float gini_index);
extern int _gini_manipulation_asm(float gini_index);

// #define NUM_CALLS 10000000  // Número de llamadas para generar datos suficientes
// #define NUM_VALUES 10       // Número de valores de prueba
#define NUM_CALLS 2            // Número de llamadas para generar datos suficientes
#define NUM_VALUES 1           // Número de valores de prueba

int main() {
    clock_t start, end;
    double cpu_time_used;

    // float test_values[NUM_VALUES] = {20.5, 30.7, 40.2, 25.9, 35.1, 45.6, 50.3, 28.4, 33.8, 42.0};
    float test_values[NUM_VALUES] = {20.5};

    int results_c[NUM_VALUES], results_asm[NUM_VALUES];
    int i, j;

    // Semilla para reproducibilidad
    srand(time(NULL));

    // ----------------------------------------------------------
    
    start = clock();
    // Prueba de _gini_manipulation_C
    for (i = 0; i < NUM_CALLS; i++) {
        for (j = 0; j < NUM_VALUES; j++) {
            results_c[j] = _gini_manipulation_C(test_values[j]);
        }
    }
    end = clock();
    cpu_time_used = ((double)(end - start)) / CLOCKS_PER_SEC;
    printf("Tiempo total (C): %f segundos\n", cpu_time_used);

    // ----------------------------------------------------------
    
    start = clock();
    // Prueba de _gini_manipulation_asm
    for (i = 0; i < NUM_CALLS; i++) {
        for (j = 0; j < NUM_VALUES; j++) {
            results_asm[j] = _gini_manipulation_asm(test_values[j]);
        }
    }
    end = clock();
    cpu_time_used = ((double)(end - start)) / CLOCKS_PER_SEC;
    printf("Tiempo total (ASM): %f segundos\n", cpu_time_used);

    // Verificar consistencia de resultados
    int consistent = 1;
    for (j = 0; j < NUM_VALUES; j++) {
        if (results_c[j] != results_asm[j]) {
            consistent = 0;
            printf("Diferencia encontrada en valor %d: C = %d, ASM = %d\n", j, results_c[j], results_asm[j]);
        }
    }
    if (consistent) {
        printf("Ambas implementaciones producen los mismos resultados.\n");
    }

    // Imprimir un resultado para evitar optimizaciones
    printf("Último resultado (C): %d\n", results_c[NUM_VALUES - 1]);
    printf("Último resultado (ASM): %d\n", results_asm[NUM_VALUES - 1]);

    return 0;
}