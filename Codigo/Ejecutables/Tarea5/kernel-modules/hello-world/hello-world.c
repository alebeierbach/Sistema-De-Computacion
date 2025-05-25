/* 
 * hello-world.c - The simplest kernel module. 
 */ 

#include <linux/module.h> /* Necesario para todos los módulos: contiene macros y funciones para registrar el módulo */
#include <linux/printk.h> /* Necesario para pr_info() y otras funciones de impresión del kernel */ 

int init_module(void) 
{ 
    pr_info("Hello world !\n"); 

    /* A non 0 return means init_module failed; module can't be loaded. */ 
    return 0; 
} 

void cleanup_module(void) 
{ 
    pr_info("Goodbye world !\n"); 
} 

MODULE_LICENSE("GPL");