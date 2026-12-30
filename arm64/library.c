/* Replay a fixed number of externally supplied events; no answer table. */
#include <stdint.h>
uint64_t branch_step(uint8_t *, unsigned, unsigned, const uint8_t *);
#define UART ((volatile uint32_t *)0x09000000UL)
#define INPUT ((const uint8_t *)0x42000000UL)
#define OUTPUT ((volatile uint64_t *)0x42100000UL)

static void put(unsigned byte)
{
    while (UART[6]&32) { }
    UART[0]=byte;
}

static void text(const char *p)
{
    while (*p) put(*p++);
}

void library_main(void)
{
    uint8_t desks[3][18];
    for (unsigned i=0; i<3; ++i)
        for (unsigned j=0; j<18; ++j) desks[i][j]=0;
    UART[12]=0x301;
    text("AXIOM39 ARM64\n");
    for (unsigned i=0; i<2048; ++i) {
        const uint8_t *p=INPUT+7*i;
        unsigned n=p[0];
        if (n<1 || n>3) return;
        uint64_t reply=branch_step(desks[n-1],n,p[1],p+2);
        OUTPUT[i]=reply;
        for (unsigned b=0; b<8; ++b) {
            unsigned byte=(reply>>(8*b))&255;
            put("0123456789abcdef"[byte>>4]);
            put("0123456789abcdef"[byte&15]);
        }
        if (i%16==15) put('\n');
    }
    __asm__ volatile ("dsb sy" ::: "memory");
    text("END39\n");
}
