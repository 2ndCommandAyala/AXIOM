/* Offline AXIOM 34 restore check. No libc, allocation, storage calls or
 * writes to either input. The caller supplies immutable, length-checked
 * arrays: 3*queued row bytes, done decisions and batches end positions. */
#include <stdint.h>

uint64_t witness_batch(const uint8_t *, unsigned, uint8_t *);

static int equal(const uint8_t *p, const uint8_t *q, unsigned n)
{
    for (unsigned i=0; i<n; ++i)
        if (p[i] != q[i]) return 0;
    return 1;
}

static int filled(const uint8_t *p, unsigned n, uint8_t value)
{
    for (unsigned i=0; i<n; ++i)
        if (p[i] != value) return 0;
    return 1;
}

static uint32_t word(const uint8_t *p)
{
    uint32_t v=0;
    for (unsigned i=0; i<4; ++i)
        v |= (uint32_t)p[i] << (8*i);
    return v;
}

/* A zero pair is valid only where the second slot has never been used.
 * Never fall back from a damaged newer checkpoint during offline restore. */
static int slot(const uint8_t *p, unsigned parity, uint32_t key,
                const uint8_t *rows, const uint8_t *expected,
                const uint8_t *ends, unsigned batches)
{
    if (filled(p,1024,0)) return 0;
    for (unsigned i=0; i<512; ++i)
        if ((p[i]^p[i+512])!=255) return -1;
    if (!equal(p,(const uint8_t *)"AX31SEQ1",8)) return -1;
    unsigned gen=word(p+8), n=word(p+16);
    if (!gen || gen>batches || (gen&1)!=parity || word(p+12) ||
        n!=ends[gen-1] || word(p+20)!=key) return -1;
    for (unsigned i=0; i<n; ++i) {
        unsigned a=p[24+2*i], b=p[25+2*i];
        if (rows[3*i]!=(a>>5) || rows[3*i+1]!=(a&31)+1 ||
            rows[3*i+2]!=(b>>4) || expected[i]!='0'+(b&15)) return -1;
    }
    return filled(p+24+2*n,488-2*n,0) ? (int)gen : -1;
}

/* Return verified guest generation or zero. Neither outcome grants RUN. */
unsigned restore_match(const uint8_t *media, unsigned length, uint32_t key,
                       const uint8_t *rows, unsigned queued,
                       const uint8_t *codes, unsigned done,
                       const uint8_t *ends, unsigned batches)
{
    static const uint8_t marker[512]="AXIOM34 DISPOSABLE QEMU ONLY";
    if (!media || length!=1048576 || !key || !rows || !ends ||
        !queued || queued>200 || !batches || batches>queued ||
        done>queued || (done && !codes)) return 0;
    unsigned previous=0, resolved=0;
    for (unsigned i=0; i<batches; ++i) {
        if (ends[i]<=previous || ends[i]>queued) return 0;
        previous=ends[i];
        if (previous==done) resolved=i+1;
    }
    if (previous!=queued || (done && !resolved)) return 0;
    if (!equal(media,marker,512) || !filled(media+3584,length-3584,0xa5)) return 0;
    if (!filled(media+2560,1024,0)) {
        for (unsigned i=0; i<512; i+=8)
            if (!equal(media+2560+i,(const uint8_t *)"AX34RUN5",8) ||
                !equal(media+3072+i,(const uint8_t *)"AX34RUN6",8)) return 0;
    }
    uint8_t expected[200];
    if (witness_batch(rows,queued,expected)!=queued ||
        !equal(expected,codes,done)) return 0;
    int a=slot(media+512,1,key,rows,expected,ends,batches);
    int b=slot(media+1536,0,key,rows,expected,ends,batches);
    if (a<1 || b<0 || (a-b!=1 && b-a!=1)) return 0;
    unsigned current=(unsigned)(a>b ? a : b);
    return (current==resolved || current==resolved+1) ? current : 0;
}
