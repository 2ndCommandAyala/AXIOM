/* Seed 28: explicit byte records, never compiler object layout or pointers.
 * The trusted caller owns a fixed-size input and a separate 16-byte slot.
 * This checks structure, not origin: the caller must bind the slot to the
 * correct stream and offset. In the guest only the supervisor can do so. */
#include "receipts.c"

static int unpack_job(struct job *j, const uint8_t *p, unsigned last, unsigned used)
{
    unsigned latest = p[0], start = p[1], wait = p[2], streak = p[3];
    unsigned confirmed = p[4], level = p[5];
    if (start > last || wait > 1 || streak > 3 || streak > used ||
        confirmed > latest || (wait && confirmed == latest) ||
        (!latest && start) || (!used && latest))
        return 0;
    unsigned expected = !confirmed ? UNKNOWN : !streak ? VERIFIED :
                        streak == 3 ? CRITICAL : FAILED;
    if ((!confirmed && streak) || level != expected)
        return 0;
    j->latest = latest;
    j->started = start;
    j->waiting = wait;
    j->streak = streak;
    j->decided.seq = confirmed ? (int64_t)confirmed : -1;
    j->decided.level = level;
    return 1;
}

/* Return the segment's decisions with the Seed 27 leading sentinel.
 * An empty segment returns 1. On error return zero and leave state intact. */
__attribute__((section(".text.resume")))
uint64_t resume_batch(const uint8_t frame[static 61], uint8_t slot[static 16])
{
    struct job jobs[2];
    unsigned used = slot[1], last = slot[2], n = frame[0];
    if (slot[0] != 1 || slot[3] || (!used && last) || n + used > MAX_EVENTS)
        return 0;
    for (unsigned k = 0; k < 2; ++k)
        if (!unpack_job(&jobs[k], slot + 4 + 6*k, last, used))
            return 0;
    uint64_t result = 1;
    for (unsigned i = 0; i < n; ++i) {
        const uint8_t *e = frame + 1 + 4*i;
        if (e[0] < last || e[1] >= 2 || e[2] == 0)
            return 0;
        last = e[0];
        int action = apply(&jobs[e[1]], last, e[2], e[3]);
        if (action < 0)
            return 0;
        result = (result << 4) | (unsigned)action;
    }
    slot[1] = used + n;
    slot[2] = last;
    for (unsigned k = 0; k < 2; ++k) {
        const struct job *j = &jobs[k];
        uint8_t *p = slot + 4 + 6*k;
        p[0] = j->latest;
        p[1] = j->started;
        p[2] = j->waiting;
        p[3] = j->streak;
        p[4] = j->decided.seq < 0 ? 0 : (uint8_t)j->decided.seq;
        p[5] = j->decided.level;
    }
    return result;
}
