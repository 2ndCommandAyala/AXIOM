/* Compare two canonical supervisor snapshots, not arbitrary disk sectors.
 * 32 x 16 bytes, LE32 committed count, LE32 pending (0 or 1).
 * The keeper commits first. A matching pending local row is NOT committed. */
#include <stdint.h>

static int valid(const uint8_t *s)
{
    unsigned n = s[512], pending = s[516];
    if (s[513] || s[514] || s[515] || s[517] || s[518] || s[519] ||
        pending > 1 || n + pending > 32) return 0;
    n += pending;
    for (unsigned i = n * 16; i < 512; ++i)
        if (s[i]) return 0;
    for (unsigned i = 0; i < n; ++i) {
        const uint8_t *p = s + 16*i;
#ifdef BATCH62
        if (p[0]!='A' || p[1]!='X' || p[2]!='6' || p[3]!='2' ||
#else
        if (p[0]!='A' || p[1]!='X' || p[2]!='5' || p[3]!='0' ||
#endif
            p[4]!='N' || p[5]!=1 || p[6]!=i+1 || !p[7] || p[7]>8 ||
            p[8]<'0' || p[8]>'9' || p[9]<'0' || p[9]>'9' ||
            (p[8]=='0' && p[9]=='0') || !p[10] || p[10]>4 ||
            p[11]<'3' || p[11]>'5' || !p[12] || p[12]>3 ||
            ((p[11]=='5') != (p[12]==3)) ||
            !p[13] || p[13]>4 || p[14] || p[15]) return 0;
        for (const uint8_t *q = s; q < p; q += 16) {
            int same = p[8]==q[8] && p[9]==q[9];
            if (p[7]<q[7] || same != (p[7]==q[7])) return 0;
            if (same && (p[10]==q[10] || p[13]<=q[13])) return 0;
        }
    }
    return 1;
}

__attribute__((section(".text.entry")))
unsigned keeper_check(const uint8_t *local, const uint8_t *keeper)
{
    if (!valid(local) || !valid(keeper)) return 0;
    unsigned a = local[512], b = keeper[512];
    if (a + local[516] > b || (a < b && keeper[516])) return 0;
    for (unsigned i = 0; i < (a + local[516])*16; ++i)
        if (local[i] != keeper[i]) return 0;
    if (a < b) return 2;             /* repair only, no wire traffic */
    if (keeper[516]) return 3;       /* identical retry of pending tail only */
    return 1;                        /* equal committed histories */
}
