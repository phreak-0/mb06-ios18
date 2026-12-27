@ syscall stubs: the kernel's SVC handler jumps to the function, which returns to lr (our caller).
    .syntax unified
    .thumb
    .text
    .global svc7, svc15
    .thumb_func
svc7:  svc 7
    bx lr
    .thumb_func
svc15: svc 15
    bx lr
