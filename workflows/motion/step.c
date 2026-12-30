/* A discrete simulation, not a hardware controller. No I/O or retained
 * proposal. Return bytes: position, armed flag, reason, zero. */
#include <stdint.h>

enum { HOLD, ARM, LEFT, RIGHT, STOP, STALE, BLOCKED, PROPOSAL, LOCKED, INVALID, LOST };
#define OUT(pos,armed,why) ((pos) | ((armed)<<8) | ((why)<<16))
#define BRAKE(reason) OUT(x,0u,(reason))

__attribute__((section(".text.entry")))
uint32_t sim_step(uint32_t state, uint32_t tick, const uint8_t *row,
                  uint64_t proposed, uint32_t completed)
{
    unsigned x=state&255, armed=state>>8;
    if (!row || x>8 || armed>1 || !tick || tick>32)
        return BRAKE(INVALID);
    unsigned goal=row[0], sent=row[1], sensed=row[2], walls=row[3], op=row[4];
    if (op==2) return BRAKE(STOP);
    if (completed!=1) return BRAKE(LOST);
    if (op>2 || walls>3 || goal>8) return BRAKE(INVALID);
    if (sent!=tick || sensed!=tick) return BRAKE(STALE);
    if (proposed>2 || (proposed==0 && x!=goal) ||
        (proposed==1 && x<=goal) || (proposed==2 && x>=goal))
        return BRAKE(PROPOSAL);
    if (op==1) {
        if (walls || proposed) return BRAKE(INVALID);
        return OUT(x,1u,ARM);
    }
    if (!armed) return BRAKE(LOCKED);
    if (!proposed) return OUT(x,1u,HOLD);
    if (walls & proposed) return BRAKE(BLOCKED);
    if (proposed==1) return OUT(x-1,1u,LEFT);
    return OUT(x+1,1u,RIGHT);
}
