/* Same translation unit for host and guest; reuse the unmodified Seed 25 policy. */
#include "policy.c"

enum { EXPIRED = 7, MAX_EVENTS = 15, GRACE = 3 };
struct job {
    struct state decided;
    unsigned latest, started, waiting, streak;
};

static int apply(struct job *j, unsigned now, unsigned generation, unsigned op)
{
    if (op == 'P' || op == 'F') {
        if (generation <= j->latest)
            return REPLAY;
        j->latest = generation;
        j->started = now;
        j->waiting = (op == 'P');
        if (j->waiting)
            return HOLD;
    } else {
        if (op != 'U' && op != 'T' && op != 'G' && op != 'B')
            return -1;
        if (!j->waiting || generation != j->latest)
            return REPLAY;
        if (now - j->started > GRACE) {
            j->waiting = 0;
            return EXPIRED;
        }
        if (op == 'U' || op == 'T')
            return HOLD;
        j->waiting = 0;
    }

    /* Never advance the decision watermark for an unconfirmed receipt. */
    if (op == 'G')
        j->streak = 0;
    else if (j->streak < 3)
        ++j->streak;
    int signal = !j->streak ? VERIFIED : j->streak == 3 ? CRITICAL : FAILED;
    return triage_step(&j->decided, generation, signal);
}

/* The caller supplies a complete 61-byte frame. One leading 1 followed by
 * ordered four-bit decisions; zero rejects the whole batch, never a prefix. */
__attribute__((section(".text.entry")))
uint64_t receipt_batch(const uint8_t frame[static 1 + MAX_EVENTS * 4])
{
    struct job jobs[2] = { {.decided = {-1, UNKNOWN}}, {.decided = {-1, UNKNOWN}} };
    unsigned n = frame[0], last = 0;
    uint64_t result = 1;
    if (!n || n > MAX_EVENTS)
        return 0;
    for (unsigned i = 0; i < n; ++i) {
        const uint8_t *e = frame + 1 + i * 4;
        if (e[0] < last || e[1] >= 2 || !e[2])
            return 0;
        last = e[0];
        int action = apply(&jobs[e[1]], last, e[2], e[3]);
        if (action < 0)
            return 0;
        result = (result << 4) | (unsigned)action;
    }
    return result;
}
