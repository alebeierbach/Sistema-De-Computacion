obj-m += hello-world.o

all:
	make -C /lib/modules/$(shell uname -r)/build M=$(PWD) modules

clean:
	make -C /lib/modules/$(shell uname -r)/build M=$(PWD) clean

# Tener en cuenta para generar el archivo .deb
install: all
	sudo install -m 644 hello-world.ko /lib/modules/$(shell uname -r)/kernel/drivers/misc/
	sudo depmod -a

uninstall:
	sudo rm -f /lib/modules/$(shell uname -r)/kernel/drivers/misc/hello-world.ko
	sudo depmod -a