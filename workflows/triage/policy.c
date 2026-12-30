/* AXIOM triage policy. No allocation, clock, I/O, or host calls.
 * One caller-owned state per job. A finished run is not a verified outcome.
 */
#include <stdint.h>

enum signal { VERIFIED, FAILED, CRITICAL, FINISHED };
enum { UNKNOWN = 3 }; /* no outcome yet, distinct from verified */
enum action { QUIET, REPLAY, HOLD, OPEN, ESCALATE, RECOVER, UPDATE };
struct state { int64_t seq; int32_t level; };

int triage_step(struct state *s, int64_t seq, int32_t signal)
{
    if (!s || s->seq < -1 || seq < 0 ||
        s->level < VERIFIED || s->level > UNKNOWN ||
        (s->seq == -1 && s->level != UNKNOWN) ||
        signal < VERIFIED || signal > FINISHED)
        return -1;
    if (seq <= s->seq)
        return REPLAY;
    s->seq = seq;
    if (signal == FINISHED)
        return HOLD;
    int32_t prior = s->level;
    s->level = signal;
    if (prior == UNKNOWN)
        return signal == VERIFIED ? QUIET : OPEN;
    if (signal == prior)
        return QUIET;
    if (signal == VERIFIED)
        return RECOVER;
    if (prior == VERIFIED)
        return OPEN;
    return signal == CRITICAL ? ESCALATE : UPDATE;
}
