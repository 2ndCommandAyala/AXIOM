/* Seed 61. Independent parser, no writer. Each input is the first
 * 129 whole sectors from one offline drive, in a fixed role. */
#include <stdint.h>
typedef uint8_t byte;
enum { BAD=0, UNSUPPORTED, RECEIVER, GAP, TAIL, LOST, OPEN, MATCH, QUIET };
enum { SECTOR=512, LIMIT=16 };

static int equal(const byte *a, const void *other, unsigned n, unsigned mask)
{
    const byte *b=other;
    for (unsigned i=0; i<n; ++i)
        if ((a[i]^b[i])!=mask) return 0;
    return 1;
}
static int blank(const byte *a, unsigned n)
{
    for (unsigned i=0; i<n; ++i) if (a[i]) return 0;
    return 1;
}
static unsigned le(const byte *a)
{
    return a[0]|((unsigned)a[1]<<8)|((unsigned)a[2]<<16)|((unsigned)a[3]<<24);
}
static int role(const byte *a, const char *label)
{
    unsigned len=0;
    while (label[len]) ++len;
#ifdef BATCH62
    return equal(a,label,len,0) && blank(a+len,504-len) && !blank(a+504,8);
#else
    return equal(a,label,len,0) && blank(a+len,SECTOR-len);
#endif
}

/* Derive a notice list rather than trusting a stored decision, count or
 * host-provided ordering. The pending bank must be the same generation. */
static int derive(const byte *q, const byte *progress, byte *jobs, byte *items)
{
    int n=0;
    for (unsigned i=0; i<4; ++i) {
        const byte *a=q+SECTOR*(1+4*i), *b=a+SECTOR;
        const byte *z=progress+SECTOR*(17+i);
        unsigned state=le(b+16), due=le(b+20);
        if (!equal(a,"AX59WORK",8,0) || le(a+8)!=i || le(a+12)!=1 ||
            le(a+16)!=1 || a[511]!=1 || !blank(a+28,483) ||
            !equal(a,b,16,0) || !equal(a+20,b+20,8,0) ||
            (state!=2 && state!=3) || b[511]!=state || !blank(b+32,479) ||
            due<12 || due>3155759996U || !equal(b,z,512,0) ||
            !equal(b,b+SECTOR,512,255)) return -1;
        for (unsigned j=0; j<16; ++j) jobs[16*i+j]=b[16+j];
        for (unsigned j=0; j<4; ++j) {
            unsigned v=b[24+j];
            if (v>3) return -1;
            unsigned code=state==2 ? 0 : v==0 ? '2' : v==3 ? '0' : '3';
            if (code!=b[28+j]) return -1;
            if (code!='3') continue;
            byte *r=items+16*n;
            ++n;
            r[0]='A'; r[1]='X';
#ifdef BATCH62
            r[2]='6'; r[3]='2';
#else
            r[2]='5'; r[3]='0';
#endif
            r[4]='N'; r[5]=1;
            r[6]=n; r[7]=1+i; r[8]='0'; r[9]='1'+i;
            r[10]=1+j; r[11]='3'; r[12]=v; r[13]=1+j; r[14]=r[15]=0;
        }
    }
    return n;
}

/* Rank = twice the number sealed, plus one for a canonical pending
 * payload. A gap, trailing junk or unrecognized notice is never a tail. */
static int rank_of(const byte *disk, const char *tag, const byte *jobs,
                   const byte *expected, unsigned count)
{
    unsigned rank=0;
    for (unsigned i=0; i<32; ++i) {
        const byte *p=disk+SECTOR*(65+2*i);
        if (blank(p,2*SECTOR)) break;
        if (i>=count || !equal(p,tag,8,0) ||
#ifdef BATCH62
            !equal(p+8,disk+504,8,0) ||
#else
            !blank(p+8,8) ||
#endif
            !equal(p+16,expected+16*i,16,0)) return -1;
        if (jobs && !equal(p+32,jobs,64,0)) return -1;
        unsigned used=jobs ? 96 : 32;
        if (!blank(p+used,SECTOR-used)) return -1;
        ++rank;
        if (blank(p+SECTOR,SECTOR)) break;
        if (!equal(p,p+SECTOR,SECTOR,255)) return -1;
        ++rank;
    }
    return blank(disk+SECTOR*(65+rank),SECTOR*(64-rank)) ? (int)rank : -1;
}

/* Bits 0..3 disposition, 4..6 pending flags (sender, view, keeper);
 * bits 8,13,18,23: five-bit derived total and three sealed counts.
 * A verdict is never permission to take any action. */
uint32_t reconcile(const byte *q,const byte *p,const byte *v,const byte *k)
{
    byte jobs[64],items[LIMIT*16];
#ifdef BATCH62
    if (!equal(q+504,p+504,8,0) || !equal(q+504,v+504,8,0) ||
        !equal(q+504,k+504,8,0)) return BAD;
    if (!role(q,"AXIOM62 WORK DISPOSABLE QEMU ONLY") ||
        !role(p,"AXIOM62 TEST DISPOSABLE QEMU ONLY") ||
        !role(v,"AXIOM62 PEER DISPOSABLE QEMU ONLY") ||
        !role(k,"AXIOM62 KEEP DISPOSABLE QEMU ONLY")) return BAD;
#else
    if (!role(q,"AXIOM60 WORK DISPOSABLE QEMU ONLY") ||
        !role(p,"AXIOM60 TEST DISPOSABLE QEMU ONLY") ||
        !role(v,"AXIOM51 PEER DISPOSABLE QEMU ONLY") ||
        !role(k,"AXIOM51 KEEP DISPOSABLE QEMU ONLY")) return BAD;
#endif
    int n=derive(q,p,jobs,items);
    if (n<0) return BAD;
#ifdef BATCH62
    int s=rank_of(q,"AX62TX01",jobs,items,n);
    int a=rank_of(v,"AX62RX01",jobs,items,n);
    int b=rank_of(k,"AX62KP01",jobs,items,n);
#else
    int s=rank_of(q,"AX60TX01",jobs,items,n);
    int a=rank_of(v,"AX51RX01",0,items,n);
    int b=rank_of(k,"AX51KP01",0,items,n);
#endif
    if (s<0 || a<0 || b<0) return BAD;
    unsigned result=(n<<8)|((s/2)<<13)|((a/2)<<18)|((b/2)<<23)
        |((s&1)<<4)|((a&1)<<5)|((b&1)<<6);
    unsigned state;
    if ((s+1)/2>b/2) state=UNSUPPORTED;
    else if (a!=b || (b&1)) state=RECEIVER;
    else if (b/2>s/2+1) state=GAP;
    else if (s&1) state=TAIL;
    else if (s<b) state=LOST;
    else if (s/2<n) state=OPEN;
    else state=n ? MATCH : QUIET;
    return result|state;
}
