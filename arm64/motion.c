/* AArch64 QEMU virt only. Supplied simulated histories, no device commands.
 * ARM runs the portable step rule, not the x86 restricted task machinery. */
#include <stdint.h>
uint32_t sim_step(uint32_t, uint32_t, const uint8_t *, uint64_t, uint32_t);
#define UART ((volatile uint32_t *)0x09000000UL)
#define TRACES ((const uint8_t *)0x42000000UL)
#define OUTPUT ((volatile uint32_t *)0x42100000UL)

static void put(unsigned byte)
{
    while (UART[6]&32) { }
    UART[0]=byte;
}

static void text(const char *p)
{
    while (*p) put(*p++);
}

void motion_main(void)
{
    UART[12]=0x301;
    text("AXIOM38 ARM64\n");
    for (unsigned run=0; run<32; ++run) {
        const uint8_t *data=TRACES+161*run;
        uint32_t state=*data++;
        for (unsigned n=0; n<32; ++n, data+=5) {
            unsigned x=state&255, g=data[0];
            unsigned proposal=g<x ? 1 : g>x ? 2 : 0;
            unsigned result=sim_step(state,n+1,data,proposal,1);
            OUTPUT[32*run+n]=result;
            state=result&65535;
            for (unsigned b=0; b<4; ++b) {
                unsigned byte=(result>>(8*b))&255;
                put("0123456789abcdef"[byte>>4]);
                put("0123456789abcdef"[byte&15]);
            }
        }
        put('\n');
    }
    __asm__ volatile ("dsb sy" ::: "memory");
    text("END38\n");
}
