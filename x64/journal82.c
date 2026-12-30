/* One shift, two marked QEMU masters, no reconstruction of authority.
 * The volatile cache is supervisor-only. Failed I/O is terminal. */
#include <stdint.h>
typedef uint8_t byte;
#include "ata_read.h"
extern unsigned prefix81(const byte *,unsigned,unsigned,unsigned);
enum { EMPTY=1, LOCKED, COMPLETE, UNCERTAIN, MAX=20 };
enum { N=2, FRONT=3, UNITS=4, TRIES=5, INDEX=6, FIRST=7, LAST=8, LEVEL=10,
       NEED=12, DONE=14, FIN=16, ROW=18, LAB=22, NOTICES=23, VETO=24,
       REQUEST=25, ITEMS=32, OUT=128, WIDTH=168 };
#define LIVE ((byte *)0x1002a0)
#define RAM ((byte *)0x100000)
typedef struct {
#ifdef SET83
    byte label[9]; /* first in the supervisor cache for local inspection */
#endif
    byte wire[MAX][512],io[512],sector[512],s[WIDTH],order[10];
    unsigned used,manual,cut;
#ifdef REPAIR84
    unsigned opened;
#endif
} Book;
_Static_assert(sizeof(Book)<=12288,"journal cache");
#define B ((Book *)0x114000)
#define X (B->s)
#define ITEM(i) (X+ITEMS+8*(i))

static void copy(byte *d,const byte *s,unsigned n)
{
    for(unsigned i=0;i<n;i++) d[i]=s[i];
}
static int equal(const byte *a,const byte *b,unsigned n)
{
    for(unsigned i=0;i<n;i++) if(a[i]!=b[i]) return 0;
    return 1;
}
static void clear(byte *d,unsigned n)
{
    for(unsigned i=0;i<n;i++) d[i]=0;
}
static int blank(const byte *d)
{
    for(unsigned i=0;i<512;i++) if(d[i]) return 0;
    return 1;
}
static int medium(unsigned unit)
{
#ifdef SET83
    if(unit>3) return 0;
    const char *id=unit==0?"AXIOM83-BASE-0000001":unit==2?"AXIOM83-KEEP-0000001":
                   unit==1?"AXIOM83-DESK-0000001":"AXIOM83-COPY-0000001";
#else
    if(unit!=0 && unit!=2) return 0;
    const char *id=unit==0?"AXIOM82-BASE-0000001":"AXIOM82-KEEP-0000001";
#endif
    byte *buf=B->io;
    if(!read_sector(unit,0,1,buf) || buf[120] || buf[121]!=8 || buf[122] || buf[123]) return 0;
    for(unsigned i=0;i<20;i++) if(buf[20+(i^1)]!=id[i]) return 0;
    for(unsigned i=0;i<40;i++) if(buf[54+(i^1)]!=(i<13?"QEMU HARDDISK"[i]:' ')) return 0;
    if(!read_sector(unit,0,0,buf)) return 0;
#ifdef SET83
    for(unsigned i=0;i<512;i++) {
        if(i>=44 && i<52) {
            if(!((buf[i]>='0' && buf[i]<='9') || (buf[i]>='A' && buf[i]<='F'))) return 0;
        } else if(buf[i]!=(i<20?id[i]:i<44?" DISPOSABLE QEMU ONLY 83"[i-20]:0)) return 0;
    }
    if(!B->label[0] && !unit) copy(B->label,buf+44,8);
    if(!equal(buf+44,B->label,8)) return 0;
#else
    for(unsigned i=0;i<512;i++)
        if(buf[i]!=(i<20?id[i]:i<44?" DISPOSABLE QEMU ONLY 82"[i-20]:0)) return 0;
#endif
    return 1;
}
static int scan(int initial)
{
    for(unsigned u=0;u<=2;u+=2) {
        if(!medium(u)) return 0;
        for(unsigned i=0;i<MAX;i++) {
            if(!read_sector(u,i+1,0,B->io)) return 0;
            if(initial && !u) copy(B->wire[i],B->io,512);
            else if(!equal(B->wire[i],B->io,512)) return 0;
        }
    }
    return 1;
}

/* Start only from bounded input and a claimed historical *request*.
 * No saved code, table, worker register, decision or counter is restored. */
static int initialize(const byte *src)
{
    unsigned n=src[N],a=src[ROW],b=src[ROW+1],x=src[ROW+2],y=src[ROW+3];
    if(n<2 || n>10 || a<1 || a>4 || b<1 || b>4 || x<1 || x>8 || y<1 || y>8 ||
       src[LAB]>6 || src[REQUEST]>1) return 0;
    X[0]=1; X[N]=n; X[LEVEL]=X[LEVEL+1]=3;
    copy(X+ROW,src+ROW,5);
    for(unsigned i=0;i<n;i++) {
        const byte *p=src+ITEMS+8*i;
        if(p[0]>1 || p[1]>99 || p[2]>3) return 0;
        copy(ITEM(i),p,3); X[NEED+p[0]]++;
    }
    if(X[NEED]<a || X[NEED+1]<b) return 0;
    if(src[REQUEST]) {
        /* Enforce both the immutable queue envelope and the per-arrival guard. */
        if(x<a+b+2 || y>=a+b+2) return 0;
        unsigned veto=prefix81(X+ITEMS,n,x,y);
        if(veto>10) return 0;
        X[REQUEST]=1; X[VETO]=veto; X[FIRST]=!veto;
    }
    return 1;
}
static unsigned next_job(void)
{
    unsigned j=B->manual?0:X[FIRST];
    return X[DONE+j]<X[NEED+j]?j:1-j;
}
static int intend(unsigned manual)
{
    if(X[UNITS]>=X[N]) return 0;
    if(manual!=B->manual) {
        if(B->manual || !X[UNITS] || manual!=X[UNITS]+1u) return 0;
        B->manual=manual;
    }
    unsigned j=next_job();
    if(X[DONE+j]>X[ROW+j]) return 0;
    for(unsigned i=0;i<X[N];i++) {
        if(ITEM(i)[0]!=j || ITEM(i)[3]) continue;
        X[INDEX]=i;
        B->order[X[UNITS]]=i+1;
        return 1;
    }
    return 0;
}
static int complete(void)
{
    unsigned lab=X[LAB];
    if(lab && X[UNITS]==(lab-1)/3) return 0;
    byte *slot=ITEM(X[INDEX]);
    unsigned j=slot[0],seq=slot[1],signal=slot[2],action=1;
    unsigned prev=X[LEVEL+j];
    if(seq<X[LAST+j]) {
        for(unsigned i=0;i<X[INDEX];i++) {
            const byte *p=ITEM(i);
            if(p[6] && p[0]==j && p[1]==seq && p[2]!=signal) action=7;
        }
    } else {
        slot[6]=1; X[LAST+j]=seq+1;
        if(signal==3) action=2;
        else {
            if(prev==3) action=signal?3:0;
            else if(prev==signal) action=0;
            else if(!signal) action=5;
            else if(!prev) action=3;
            else action=signal==2?4:6;
            X[LEVEL+j]=signal;
        }
    }
    slot[7]=X[LEVEL+j]; slot[3]=1+action;
    slot[4]=++X[UNITS]; X[TRIES]=X[UNITS];
    if(++X[DONE+j]==X[NEED+j]) X[FIN+j]=X[UNITS];
    while(X[FRONT]<X[N]) {
        byte *p=ITEM(X[FRONT]);
        if(!p[3]) break;
        p[5]=X[UNITS]; X[FRONT]++;
        if(p[3]>=4 && p[3]<=7) {
            byte *out=X+OUT+4*X[NOTICES];
            out[0]=p[0]; out[1]=p[1]; out[2]=p[3]-1; out[3]=p[5]; X[NOTICES]++;
        }
    }
    if(X[UNITS]==X[N]) X[0]=2;
    return 1;
}
static void encode(void)
{
    byte *s=B->sector;
    clear(s,512);
#ifdef SET83
    copy(s,(const byte *)"AX83LOG1",8);
    copy(s+192,B->label,8);
#else
    copy(s,(const byte *)"AX82LOG1",8);
#endif
    s[8]=B->used+1; s[9]=B->manual; s[10]=X[INDEX]; s[11]=X[UNITS];
    copy(s+12,B->order,10);
    copy(s+24,X,WIDTH);
    for(unsigned i=0;i<256;i++) s[256+i]=255-s[i];
}
static int recover(void)
{
    clear((byte *)B,sizeof(*B));
    if(!scan(1)) return 0;
    for(unsigned i=0;i<MAX;i++) {
        byte *raw=B->wire[i];
        if(blank(raw)) continue;
        if(i!=B->used) return 0;
        if(!i && !initialize(raw+24)) return 0;
        if(!(i&1)?!intend(raw[9]):!complete()) return 0;
        encode();
        if(!equal(raw,B->sector,512)) return 0;
        B->used++;
    }
    if(!B->used) return EMPTY;
    copy(LIVE,X,WIDTH);
    unsigned a=X[FIN],b=X[FIN+1];
    if(a || b) {
        RAM[0x214]=(!b || (a && a<b))?'A':'B';
        if(a && b) RAM[0x215]=RAM[0x214]^3;
    }
    RAM[0x21c]=!!a+!!b;
    RAM[0x23f]=!!B->manual;
    if(B->used&1) return UNCERTAIN;
    return X[0]==2?COMPLETE:LOCKED;
}

/* The drill build parks after a verified sector, before any later step. */
static int write_one(unsigned u,unsigned lba)
{
#ifdef REVIEWER83
    if((u!=1 && u!=3) || lba>2) return 0;
#elif defined(SET83)
    if(u!=0 && u!=2) return 0;
#endif
    if(lba<1 || lba>MAX || !medium(u) || !read_sector(u,lba,0,B->io) || !blank(B->io)) return 0;
#ifdef REVIEWER83
    unsigned port=u==3?0x170:0x1f0;
    out(port+6,0xf0);
#else
    unsigned port=u?0x170:0x1f0;
    out(port+6,0xe0);
#endif
    for(unsigned i=0;i<4;i++) (void)in(port+0x206);
    if(!ready(port,0)) return 0;
    out(port+2,1); out(port+3,lba); out(port+4,0); out(port+5,0); out(port+7,0x30);
    if(!ready(port,8)) return 0;
    unsigned count=256;
    const byte *src=B->sector;
    __asm__ volatile("cld; rep outsw":"+S"(src),"+c"(count):"d"((uint16_t)port):"memory");
    if(!ready(port,0)) return 0;
    out(port+7,0xe7);
    if(!ready(port,0) || !read_sector(u,lba,0,B->io) || !equal(B->sector,B->io,512)) return 0;
    RAM[0x23d]++;
    if(B->cut && RAM[0x23d]==B->cut) {
        *(volatile byte *)0x10023e=1;
        for(;;) __asm__ volatile("cli; hlt":::"memory");
    }
    return 1;
}

#ifdef SET83
#include "review83.h"
#endif

__attribute__((section(".text.entry")))
unsigned journal82(unsigned op,unsigned cut)
{
    if(!op) {
        unsigned status=recover();
        B->cut=cut;
#ifdef SET83
        return open83(status);
#else
        return status;
#endif
    }
#ifdef REPAIR84
    return op==6 ? mend84() : 0;
#elif defined(REVIEWER83)
    return op==5 ? accept83() : 0;
#else
#ifdef SET83
    if(progress83(0)!=0) return 0;
#endif
    if(!scan(0)) return 0;
#ifdef PREVIEW90
    /* Inspection never encodes, appends or changes the cached record. */
    if(op==7)
        return X[0]==2 && X[FRONT]==X[N] && B->used==2u*X[N] &&
               equal(X,LIVE,WIDTH);
#endif
    if(op==3 || op==4) {
        if(!B->used || B->used%2 || X[0]!=1 || !equal(X,LIVE,WIDTH)) return 0;
        if(op==4 && !B->manual) B->manual=X[UNITS]+1;
        if(op==3 && B->manual) return 0;
        RAM[0x23f]=!!B->manual;
        return 1+next_job();
    }
    if(B->used>=MAX) return 0;
    if(op==1) {
        if(B->used&1 || (!B->used && !initialize(LIVE)) || !intend(B->manual)) return 0;
        if(RAM[0x200]!=ITEM(X[INDEX])[0]) return 0;
    } else if(op==2) {
        if(!(B->used&1) || !complete()) return 0;
    } else return 0;
    if(!equal(X,LIVE,WIDTH)) return 0;
    encode();
    unsigned lba=B->used+1;
    if(!write_one(0,lba) || !write_one(2,lba)) return 0;
    copy(B->wire[B->used],B->sector,512);
    B->used++;
#ifdef SET83
    if(progress83(0)!=0) return 0;
#endif
    return scan(0);
#endif
}
