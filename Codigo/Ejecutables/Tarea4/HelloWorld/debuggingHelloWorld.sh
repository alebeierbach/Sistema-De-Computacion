# Script para correr HelloWorld.S en QEMU y hacer debugging con GDB

echo "  -> Assembling..."
as --32 -g -o HelloWorld.o HelloWorld.S

echo "  -> Generating ELF for GDB..."
ld -m elf_i386 -Ttext 0x7c00 -o HelloWorld.elf HelloWorld.o

echo "  -> Launching QEMU in debug mode..."
qemu-system-i386 -fda HelloWorld.img -boot a -s -S -monitor stdio

echo "  -> Open another terminal and run:"
echo "     gdb HelloWorld.elf"