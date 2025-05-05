# !bin/bash

echo "  -> Assembling..."
as -g -o RealToProtected.o RealToProtected.S

echo "  -> Linking..."
ld --oformat binary -o RealToProtected.img -T ../link.ld RealToProtected.o

echo "  -> Launching QEMU in debug mode..."
qemu-system-i386 -hda RealToProtected.img