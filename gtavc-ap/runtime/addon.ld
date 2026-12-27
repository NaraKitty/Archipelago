ENTRY(frame)
SECTIONS {
  . = 0x006CE8C0;
  .config : { *(.config) }
  .text : { *(.text .text.*) }
  .rodata : { *(.rodata .rodata.*) }
  .data : { *(.data .data.*) *(.sdata .sdata.*) }
  .bss : { *(.bss .bss.*) *(.sbss .sbss.*) *(COMMON) }
  _end = .;
  /DISCARD/ : { *(.reginfo) *(.MIPS.*) *(.pdr) *(.comment) *(.note*) *(.gnu.*) *(.eh_frame*) *(.mdebug*) }
}
