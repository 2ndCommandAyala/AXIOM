/* Accept exactly one canonical payload and its inverted companion sector.
 * Neither text field is code, an authority, a path, or a wire request. */
#include <stdint.h>
typedef uint8_t byte;
static unsigned word(const byte *p) { return p[0]+256u*p[1]; }
static int padded(const byte *s, unsigned n, unsigned cap)
{
    if (n>cap) return 0;
    for (unsigned i=0;i<cap;++i)
        if (i<n ? (s[i]<32 || s[i]>126) : s[i]!=0) return 0;
    return 1;
}

/* Returns -1 if invalid, else the supervisor's expected ID (0 = no work).
 * Four 32-bit words: pending work only, no titles, status flags or labels. */
int project63(const byte *p,unsigned desk,uint32_t *out)
{
    for (unsigned i=0;i<4;++i) out[i]=0;
    if (desk<1 || desk>2 || p[8]!=desk || p[9] || !word(p+10) ||
        !p[12] || p[12]>60 || !padded(p+13,0,3) ||
        !padded(p+16,p[12],64) || !padded(p+272,0,240)) return -1;
    for (unsigned i=0;i<8;++i)
        if (p[i]!=(byte)"AX63COPY"[i]) return -1;
    for (unsigned i=0;i<512;++i)
        if ((p[i]^p[i+512])!=255) return -1;
    for (unsigned i=0;i<4;++i) {
        const byte *r=p+80+i*48;
        if (!r[0] || (r[1]!=1 && r[1]!=2) || !word(r+2) ||
            !r[4] || r[4]>41 || !padded(r+5,r[4],43)) return -1;
        for (unsigned j=0;j<i;++j)
            if (p[80+j*48]==r[0]) return -1;
    }
    /* Compare pairs of original records without relying on the planner's
     * packed-key ordering. A tie belongs to the lower task ID. */
    unsigned n=0;
    int winner=0;
    for (unsigned i=0;i<4;++i) {
        const byte *a=p+80+i*48;
        if (a[1]!=1) continue;
        out[n++]=a[0]+(word(a+2)<<8);
        unsigned first=1;
        for (unsigned j=0;j<4;++j) {
            const byte *b=p+80+j*48;
            if (b[1]==1 && (word(b+2)<word(a+2) ||
                (word(b+2)==word(a+2) && b[0]<a[0]))) first=0;
        }
        if (first) winner=a[0];
    }
    return winner;
}
