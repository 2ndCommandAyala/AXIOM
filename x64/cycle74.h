/* A run ID contains both digits. The level is never reset at rollover.
 * Admission and disk validation must accept the same forward edges. */
static int forward74(int64_t prior,unsigned id)
{
    if (id>99 || id<=prior) return 0;
    if (prior<0) return id<10;
    return id/10==(unsigned)prior/10 || id==prior+1;
}

static void job74(unsigned row,unsigned job,int64_t id)
{
    text(row,2,7,job?"Job B   Cycle/run:":"Job A   Cycle/run:");
    if (id<0) text(row,22,7,"-");
    else {
        num(row,21,id/10);
        text(row,22,7,"/");
        num(row,23,id%10);
    }
}

/* The pending journal contains an observation, never a confirmation.
 * One fresh Y covers only the exact displayed observation. */
static unsigned review74(unsigned job,unsigned id,unsigned signal,
                         const struct state *old,unsigned written)
{
    heading68(written?"PENDING   /   Finish this interrupted event?":
                      "NEW CYCLE   /   Accept this first observation?");
    job74(6,job,id);
    text(8,2,7,signal==VERIFIED?"VERIFIED":signal==FINISHED?"FINISHED (unverified)":level70(signal));
    text(10,2,7,"Verified writes out of 4:");
    num(10,30,written);
    text(12,2,7,"Prior:");
    job74(13,job,old->seq);
    text(13,29,11,level70(old->level));
    text(16,2,14,"Y confirms this event. Esc returns. F10 stops.");
    if (in(0x64)&1) return STOP;
    return key(written?11:13);
}
