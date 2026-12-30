/* Pure supervisor code. Both tables are private snapshots, not user pointers.
 * A zero result allows review, never activation. No model or training data. */
#include <stdint.h>

static inline unsigned late(unsigned t, unsigned due)
{
    return t>due ? t-due : 0;
}

unsigned gate79(const uint8_t *candidate, unsigned count, const uint8_t *active)
{
    unsigned better=0;
    if (!candidate || count!=1024 || !active) return 1025;
    for (unsigned i=0;i<1024;i++) {
        unsigned p=candidate[i], q=active[i];
        if (p>1 || q>1) return 1026;
        unsigned da=1+i/8%8, db=1+i%8;
        for (unsigned m=0;m<4;m++) {
            unsigned a=1+i/256+(m&1), b=1+i/64%4+(m>>1);
            unsigned first_a=late(a,da), last_a=late(a+b,da);
            unsigned first_b=late(b,db), last_b=late(a+b,db);
            unsigned pa=p?last_a:first_a, pb=p?first_b:last_b;
            unsigned qa=q?last_a:first_a, qb=q?first_b:last_b;
            if (pa>first_a || pb>last_b || pa>qa || pb>qb) return i+1;
            better |= (pa<qa || pb<qb);
        }
    }
    return better ? 0 : 1027;
}
