# Script para correr RealToProtected.S en QEMU y hacer debugging con GDB

echo "  -> Assembling..."
as --32 -g -o RealToProtected.o RealToProtected.S

echo "  -> Generating ELF for GDB..."
ld -m elf_i386 -Ttext 0x7c00 -o RealToProtected.elf RealToProtected.o

echo "  -> Launching QEMU in debug mode..."
qemu-system-i386 -fda RealToProtected.img -boot a -s -S -monitor stdio

echo "  -> Open another terminal and run:"
echo "     gdb RealToProtected.elf"