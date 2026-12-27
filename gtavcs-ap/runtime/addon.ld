ENTRY(frame)
SECTIONS {
  . = 0x0074E000;
  .config : { *(.config) }
  .text : { *(.text .text.*) }
  .rodata : { *(.rodata .rodata.*) }
  .data : { *(.data .data.*) *(.sdata .sdata.*) }
  ASSERT(. <= 0x00758C00, "the add-on runs into the mailbox")
  . = 0x00758E80;       /* behind the mailbox */
  .bss : { *(.bss .bss.*) *(.sbss .sbss.*) *(COMMON) }
  _end = .;
  /DISCARD/ : { *(.reginfo) *(.MIPS.*) *(.pdr) *(.comment) *(.note*) *(.gnu.*) *(.eh_frame*) *(.mdebug*) }
}
