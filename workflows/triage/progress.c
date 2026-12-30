/* Offline recovery with an independently retained manifest.
 * Frame: key LE32, queued, resolved, number of batches, nine zero bytes;
 * 600 row bytes, 200 action bytes, 200 batch ends, eight zero bytes.
 * Transport and file checks are external. Freshness requires a trusted
 * current manifest; this is not an authentication or monotonicity device. */
#include <stdint.h>
unsigned restore_match(const uint8_t *, unsigned, uint32_t, const uint8_t *,
                       unsigned, const uint8_t *, unsigned, const uint8_t *, unsigned);
uint64_t witness_batch(const uint8_t *, unsigned, uint8_t *);

static unsigned key(const uint8_t *p)
{
    return p[0]|(p[1]<<8)|(p[2]<<16)|((uint32_t)p[3]<<24);
}

static int clear(const uint8_t *p, unsigned start, unsigned end)
{
    for (unsigned i=start; i<end; ++i)
        if (p[i]) return 0;
    return 1;
}

int progress_valid(const uint8_t *p, unsigned length)
{
    if (!p || length!=1024 || !key(p)) return 0;
    unsigned n=p[4], done=p[5], batches=p[6];
    if (!n || n>200 || done>n || !batches || batches>n) return 0;
    if (!clear(p,7,16) || !clear(p,16+3*n,616) ||
        !clear(p,616+done,816) || !clear(p,816+batches,1024)) return 0;
    unsigned last=0, boundary=(done==0);
    for (unsigned i=0; i<batches; ++i) {
        if (p[816+i]<=last) return 0;
        last=p[816+i];
        if (last==done) boundary=1;
    }
    uint8_t expected[200];
    if (last!=n || !boundary || witness_batch(p+16,n,expected)!=n) return 0;
    for (unsigned i=0; i<done; ++i)
        if (p[616+i]!=expected[i]) return 0;
    return 1;
}

unsigned progress_match(const uint8_t *media, unsigned size, const uint8_t *q,
                        unsigned qlen, const uint8_t *p, unsigned plen)
{
    if (!progress_valid(p,plen) || !progress_valid(q,qlen)) return 0;
    /* Bind even the pending suffix and splits no longer on the disk. */
    if (q[5]>p[5]) return 0;
    for (unsigned i=0; i<1024; ++i) {
        if (i==5 || (i>=616u+q[5] && i<816)) continue;
        if (q[i]!=p[i]) return 0;
    }
    unsigned gen=restore_match(media,size,key(q),q+16,q[4],q+616,q[5],q+816,q[6]);
    if (!gen || gen>q[6] || q[815+gen]!=p[5]) return 0;
    return gen;
}
