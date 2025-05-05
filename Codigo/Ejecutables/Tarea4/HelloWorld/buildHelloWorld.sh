# Script para correr HelloWorld.S en QEMU.

echo "  -> Assembling..."
as -g -o HelloWorld.o HelloWorld.S

echo "  -> Linking..."
ld --oformat binary -o HelloWorld.img -T ../link.ld HelloWorld.o

echo "  -> Launching QEMU in debug mode..."
qemu-system-x86_64 -hda HelloWorld.img