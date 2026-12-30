/* Only observation triples enter this isolated worker. No forecast or labels. */
#include "policy.c"

enum { LIMIT = 400, JOBS = 8, RUNS = 32 };
struct job {
    struct state policy;
    unsigned failures;
    uint8_t seen[RUNS];
};

/* Output is staged and discarded on any failure. The supervisor fixes both
 * buffer locations and verifies the length before making a result visible. */
__attribute__((section(".text.entry")))
uint64_t observed_batch(const uint8_t *events, unsigned n, uint8_t *out)
{
    struct job jobs[JOBS] = {0};
    if (n == 0 || n > LIMIT)
        return 0;
    for (unsigned i = 0; i < JOBS; ++i) {
        jobs[i].policy.seq = -1;
        jobs[i].policy.level = UNKNOWN;
    }
    for (unsigned i = 0; i < n; ++i) {
        const uint8_t *e = events + 3*i;
        unsigned id = e[0], seq = e[1], obs = e[2];
        if (id >= JOBS || !seq || seq > RUNS || obs > 3)
            return 0;
        struct job *j = &jobs[id];
        uint8_t *prior = &j->seen[seq-1];
        if (*prior) {
            if (*prior != obs + 1)
                return 0;
            out[i] = '0' + REPLAY;
            continue;
        }
        if (seq != (j->policy.seq < 0 ? 1 : (unsigned)j->policy.seq + 1))
            return 0;
        *prior = obs + 1;
        int signal = FINISHED;
        if (obs == 3) {
            j->failures = 0;
            signal = VERIFIED;
        } else if (obs) {
            if (j->failures < 3)
                ++j->failures;
            signal = j->failures == 3 ? CRITICAL : FAILED;
        }
        int action = triage_step(&j->policy, seq, signal);
        if (action < QUIET || action > RECOVER)
            return 0;
        out[i] = '0' + action;
    }
    return n;
}
