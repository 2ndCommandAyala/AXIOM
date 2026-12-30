/* No model, features, examples or score here. Validate a complete frozen
 * snapshot. 0 means admissible, not authorized. Other values are refusals. */
#include <stdint.h>
static unsigned late77(unsigned finish,unsigned due)
{
    return finish>due?finish-due:0;
}
unsigned gate77(const uint8_t *order,unsigned count)
{
    if (!order || count!=1024) return 1025;
    for (unsigned i=0;i<count;i++) {
        if (!order[i]) continue;
        if (order[i]!=1) return 1026;
        unsigned a=1+i/256,b=1+i/64%4,da=1+i/8%8,db=1+i%8;
        for (unsigned mask=0;mask<4;++mask) {
            unsigned x=a+(mask&1),y=b+(mask>>1);
            if (late77(x+y,da)>late77(x,da) ||
                late77(y,db)>late77(x+y,db)) return 1+i;
        }
    }
    return 0;
}
