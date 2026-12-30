/* Independent bounded supervisor check. Simulate each binary duration
 * realization directly. No prefix shortcut, Lisp state or expected index. */
#include <stdint.h>
__attribute__((section(".text.entry")))
unsigned select_order(const uint8_t *jobs, const uint8_t *table)
{
    unsigned best=0, score=~0u, previous=0;
    for (unsigned k=0; k<24; ++k) {
        const uint8_t *p=table+4*k;
        unsigned seen=0, key=0;
        for (unsigned i=0; i<4; ++i) {
            if (p[i]>=4) return 255;
            seen|=1u<<p[i];
            key=4*key+p[i];
        }
        /* 24 distinct, increasing, valid permutations exhaust this set. */
        if (seen!=15 || key<=previous) return 255;
        previous=key;
        unsigned cost=0, unsafe=0;
        for (unsigned mask=0; mask<16; ++mask) {
            unsigned t=0, base[4];
            for (unsigned i=0; i<4; ++i) {
                t+=jobs[2*i]+((mask>>i)&1);
                base[i]=t;
            }
            t=0;
            for (unsigned i=0; i<4; ++i) {
                unsigned j=p[i], due=jobs[2*j+1];
                t+=jobs[2*j]+((mask>>j)&1);
                if (t>due) {
                    if (t>base[j]) unsafe=1;
                    if (!mask) cost+=256+t-due;
                }
            }
        }
        if (!unsafe && cost<score) { score=cost; best=k; }
    }
    return best;
}
