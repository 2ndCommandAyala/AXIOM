/* Same classifier on an emulated AArch64 board. No guest answer key. */
#include <stdint.h>
unsigned keeper_check(const uint8_t *, const uint8_t *);
#define UART ((volatile uint32_t *)0x09000000UL)
#define INPUT ((const uint8_t *)0x42200000UL)
#define OUTPUT ((volatile uint8_t *)0x42100000UL)

static void put(unsigned b)
{
    while (UART[6] & 32) { }
    UART[0]=b;
}

static void text(const char *s)
{
    while (*s) put(*s++);
}

void check_backups(void)
{
    UART[12]=0x301;
    text("AXIOM51 ARM64\n");
    for (unsigned i=0; i<1280; ++i) {
        const uint8_t *p=INPUT+1040*i;
        unsigned result=keeper_check(p,p+520);
        if (result>3) return;
        OUTPUT[i]=(uint8_t)result;
        put('0'+result);
        if (i%32==31) put('\n');
    }
    __asm__ volatile ("dsb sy" ::: "memory");
    text("END51\n");
}
