/**
 * 	Este es un esqueleto típico de un módulo de kernel muy básico. 
 *  No hace más que imprimir mensajes al cargarse y descargarse, lo que lo convierte en una excelente forma de:
 *  > Verificar que puedes compilar e insertar un módulo correctamente.
 *  > Entender cómo se estructura un módulo en el kernel.
 *  > Practicar el uso de herramientas como insmod, rmmod, dmesg, y modinfo.
 * 	
 * Es el primer paso antes de desarrollar módulos más complejos, como drivers de dispositivos, 
 * interceptores de llamadas al sistema o manipuladores de hardware.
 */
// Cabeceras que permiten usar funciones y macros del núcleo de Linux.
#include <linux/module.h>	/* Requerido por todos los módulos: define macros como module_init y module_exit */
#include <linux/kernel.h>	/* Define macros de impresión como KERN_INFO */

// Estas macros proporcionan metadatos sobre el módulo, útiles para herramientas como modinfo.
MODULE_LICENSE("GPL"); 	/* Licencia del módulo: "GPL" permite usar símbolos con licencia GPL del kernel */
MODULE_DESCRIPTION("Nuestro modulo");  		/* Breve descripción, visible con modinfo */
MODULE_AUTHOR("Arrieta, Beierbach, Mugni"); /* Autor del módulo */

// Se declaran las funciones que se ejecutarán al cargar (init) y descargar (clean) el módulo. 
// Estas funciones deben cumplir una firma esperada por el kernel.
int modulo_lin_init(void);
void modulo_lin_clean(void);

/* Función que se invoca cuando se carga el módulo en el kernel */
// Esta función se ejecuta cuando usás insmod para cargar el módulo. 
// El printk escribe en el log del kernel (visible con dmesg), y 
// return 0 indica que la carga fue exitosa.
int modulo_lin_init(void)
{
	printk(KERN_INFO "Modulo cargado en el kernel.\n");

	/* Devolver 0 para indicar una carga correcta del módulo */
	return 0;
}

/* Función que se invoca cuando se descarga el módulo del kernel */
// Esta función se ejecuta al hacer rmmod. 
// También imprime un mensaje para confirmar que se descargó correctamente.
void modulo_lin_clean(void)
{
	printk(KERN_INFO "Modulo descargado del kernel.\n");
}

/* Declaración de funciones init y exit */
module_init(modulo_lin_init);   // Registra la función de inicialización
module_exit(modulo_lin_clean);  // Registra la función de limpieza

