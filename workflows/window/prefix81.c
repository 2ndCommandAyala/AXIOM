/* Supervisor-owned snapshots, before any worker grant. Each slot starts
 * with a job byte. No outcome, sequence number or model score is read. */
#include <stdint.h>

/* 0 permits the requested BA, 1..10 identifies the first unsafe arrival,
 * 11 means invalid input. AB remains independent of the model. */
unsigned prefix81(const uint8_t *slots, unsigned n, unsigned da, unsigned db)
{
    if (!slots || n<2 || n>10 || !da || da>8 || !db || db>8) return 11;
    unsigned b=0;
    for (unsigned i=0;i<n;i++) {
        if (slots[8*i]>1) return 11;
        b+=slots[8*i];
    }
    unsigned a=n-b;
    if (!a || !b) return 11;
    unsigned seen_a=0,seen_b=0;
    for (unsigned i=0;i<n;i++) {
        unsigned job=slots[8*i];
        if (job) seen_b++;
        else seen_a++;
        /* When the prefix includes any second-queue work, all of the
         * first queue must finish. Otherwise only its prefix is needed. */
        unsigned ab=seen_b ? a+seen_b : seen_a;
        unsigned ba=seen_a ? b+seen_a : seen_b;
        if (ba>ab && ba>(job?db:da)) return i+1;
    }
    return 0;
}
