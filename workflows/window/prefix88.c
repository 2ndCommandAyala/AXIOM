/* Same calling convention as the deadline-only guard. Only supervisor
 * input fields are consulted. Invalid input has priority over a veto. */
#include <stdint.h>

unsigned prefix81(const uint8_t *slots, unsigned n, unsigned da, unsigned db)
{
    if (!slots || n<2 || n>10 || !da || da>8 || !db || db>8) return 11;
    unsigned b=0;
    for (unsigned i=0;i<n;i++) {
        const uint8_t *p=slots+8*i;
        if (p[0]>1 || p[1]>99 || p[2]>3) return 11;
        b+=p[0];
    }
    unsigned a=n-b;
    if (!a || !b) return 11;
    unsigned seen_a=0,seen_b=0;
    for (unsigned i=0;i<n;i++) {
        const uint8_t *p=slots+8*i;
        if (p[0]) seen_b++;
        else seen_a++;
        unsigned ab=seen_b ? a+seen_b : seen_a;
        unsigned ba=seen_a ? b+seen_a : seen_b;
        /* A critical signal is protected before its action is known.
         * This includes retries, stale inputs and disputes. */
        if (ba>ab && (p[2]==2 || ba>(p[0]?db:da))) return i+1;
    }
    return 0;
}
