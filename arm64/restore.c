/* QEMU virt only. No firmware calls, host OS, disk access or label table. */
#include <stdint.h>
unsigned restore_match(const uint8_t *, unsigned, uint32_t, const uint8_t *,
                       unsigned, const uint8_t *, unsigned, const uint8_t *, unsigned);

#define UART ((volatile uint32_t *)0x09000000UL)
#define DISKS ((const uint8_t *)0x41000000UL)
#define QUEUES ((const uint8_t *)0x42000000UL)
#define OUTPUT ((volatile uint8_t *)0x42100000UL)
enum { COUNT = 14, MIB = 1048576 };

static void emit(unsigned c)
{
    while (UART[6]&32) { }
    UART[0]=c;
}

static void text(const char *s)
{
    while (*s) emit(*s++);
}

void check_backups(void)
{
    UART[12]=0x301;
    text("AXIOM36 ARM64\n");
    for (unsigned i=0; i<COUNT; ++i) {
        const uint8_t *q = QUEUES + 1024*i;
        uint32_t key = q[0] | (q[1]<<8) | (q[2]<<16) | ((uint32_t)q[3]<<24);
        for (unsigned j=0; j<COUNT; ++j) {
            unsigned g = restore_match(DISKS + MIB*j,MIB,key,
                                       q+16,q[4],q+616,q[5],q+816,q[6]);
            OUTPUT[COUNT*i+j]=(uint8_t)g;
            emit('0'+g);
        }
        emit('\n');
    }
    __asm__ volatile ("dsb sy" ::: "memory");
    text("END36\n");
}
