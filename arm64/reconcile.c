/* Image table is a bank of raw 129-sector prefixes. Four indices per
 * check; the host supplies no classifications or expected counts. */
#include <stdint.h>
typedef uint8_t byte;
uint32_t reconcile(const byte *, const byte *, const byte *, const byte *);
#define UART ((volatile uint32_t *)0x09000000UL)
#define TABLE ((const byte *)0x42400000UL)
#define INDEX ((const byte *)0x42200000UL)
#define OUTPUT ((volatile uint32_t *)0x42100000UL)
#define DISK(i) (TABLE+(129*512)*idx[i])

static void put(unsigned b)
{
    while (UART[6]&32) { }
    UART[0]=b;
}
static void text(const char *s)
{
    while (*s) put(*s++);
}
void check_backups(void)
{
    UART[12]=0x301;
    text("AXIOM61 ARM64\n");
    for (unsigned n=0;n<1408;++n) {
        const byte *idx=INDEX+4*n;
        uint32_t r=reconcile(DISK(0),DISK(1),DISK(2),DISK(3));
        OUTPUT[n]=r;
        for (unsigned j=0;j<4;++j) {
            put("0123456789abcdef"[(r>>4)&15]);
            put("0123456789abcdef"[r&15]);
            r>>=8;
        }
        if (n%32==31) put('\n');
    }
    __asm__ volatile ("dsb sy" ::: "memory");
    text("END61\n");
}
