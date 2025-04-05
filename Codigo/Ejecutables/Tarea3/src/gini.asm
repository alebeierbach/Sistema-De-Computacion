section .text
    global gini_manipulation_asm

gini_manipulation_asm:
    push rbp
    mov rbp, rsp

    ; `gini_index` (float) viene por XMM0 en 64 bits
    sub rsp, 4                      ; Reservamos espacio para el int result
    cvttss2si eax, xmm0             ; Convert float (in xmm0) to int (in eax)
    add eax, 1                      ; Incrementamos

    leave
    ret