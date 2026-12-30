/* One owner, eight single-use slots for a simulated day. Serial packets
 * cannot select the branch identity or supply the local keyboard argument. */
#include <stdint.h>

enum { OFFER=1, NEW, RECEIPT, ABSENT, TAKEN, REUSED, CLOSED, STALE,
       ROUTE, INVALID, OPENED, SHUT, UNCHANGED, EXHAUSTED };

__attribute__((section(".text.entry")))
uint64_t branch_step(uint8_t *s, unsigned node, unsigned key, const uint8_t *p)
{
    /* s: generation, open flag, eight request IDs and eight generations.
     * Never clear a used slot on reopen. Old grants cease to validate. */
    unsigned code, op=0, slot=0, id=0, free=0;
    if (key) {
        if (key=='c') {
            s[1]=0;
            code=SHUT;
        } else if (key!='o') code=INVALID;
        else if (s[1]) code=UNCHANGED;
        else if (s[0]==255) code=EXHAUSTED;
        else {
            ++s[0];
            s[1]=1;
            code=OPENED;
        }
    } else {
        op=p[0];
        slot=p[3];
        id=p[4];
        if (p[1]!=node) code=ROUTE;
        else if (op==1) code=(p[2] || slot || id) ? INVALID : OFFER;
        else if ((op!=2 && op!=3) || !slot || slot>8 || !id) code=INVALID;
        else if (!s[1]) code=CLOSED;
        else if (p[2]!=s[0]) code=STALE;
        else {
            unsigned i=slot-1;
            if (s[2+i]==id && s[10+i]==s[0]) code=RECEIPT;
            else if (op==3) code=ABSENT;  /* status, never reserve */
            else if (s[2+i]) code=TAKEN;
            else {
                code=NEW;
                for (unsigned j=0;j<8;++j)
                    if (s[2+j]==id) code=REUSED;
                if (code==NEW) {
                    s[2+i]=id;
                    s[10+i]=s[0];
                }
            }
        }
    }
    if (s[1])
        for (unsigned i=0;i<8;++i)
            if (!s[2+i]) free|=1u<<i;
    return code | node<<8 | (unsigned)s[0]<<16 | free<<24 |
           (uint64_t)s[1]<<32 | (uint64_t)op<<40 |
           (uint64_t)slot<<48 | (uint64_t)id<<56;
}
