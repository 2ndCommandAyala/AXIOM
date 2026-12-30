/* Separate disposable QEMU image. Base pair at 1/2, edits at 3/4 ...
 * 9/10. RAW[0..1023] is the last sealed snapshot after a successful scan.
 * All temporary images are kept in the existing supervisor scratch page. */
#define NEXT64 (RAW+1024)
#define PREV64 (RAW+2048)
#define WANT64 (RAW+2560)
#define IO64   (RAW+3584)
typedef struct {
    unsigned count,order,tail;
#ifdef PAIR65
    unsigned phase;
#endif
} History;

static int match64(const byte *a,const byte *b,unsigned n)
{
    for (unsigned i=0;i<n;++i) if (a[i]!=b[i]) return 0;
    return 1;
}
static int empty64(const byte *p)
{
    for (unsigned i=0;i<512;++i) if (p[i]) return 0;
    return 1;
}
static void copy64(byte *a,const byte *b,unsigned n)
{
    for (unsigned i=0;i<n;++i) a[i]=b[i];
}
static unsigned revision64(void)
{
    return RAW[10]+256u*RAW[11];
}
static int media64(unsigned d)
{
#ifdef PAIR65
    if (d<1 || d>4 || !read_sector(d-1,0,1,IO64)) return 0;
    const char *serial=d==1?"AXIOM65-WORK-0000001":d==2?"AXIOM65-WORK-0000002":
                       d==3?"AXIOM65-COPY-0000001":"AXIOM65-COPY-0000002";
#else
    const char *serial=d==1?"AXIOM64-EDIT-0000001":"AXIOM64-EDIT-0000002";
    if (d<1 || d>2 || !read_sector(d-1,0,1,IO64)) return 0;
#endif
    if (IO64[120] || IO64[121]!=8 || IO64[122] || IO64[123]) return 0;
    for (unsigned i=0;i<20;++i)
        if (IO64[20+(i^1)]!=serial[i]) return 0;
    for (unsigned i=0;i<40;++i)
        if (IO64[54+(i^1)]!=(i<13?"QEMU HARDDISK"[i]:' ')) return 0;
    if (!read_sector(d-1,0,0,IO64)) return 0;
#ifdef PAIR65
    for (unsigned i=0;i<512;++i)
        if (IO64[i]!=(i<20?serial[i]:i<44?" DISPOSABLE QEMU ONLY 65"[i-20]:0)) return 0;
#else
    for (unsigned i=0;i<512;++i)
        if (IO64[i]!=(i<20?serial[i]:i<44?" DISPOSABLE QEMU ONLY 64"[i-20]:0)) return 0;
#endif
    return 1;
}

/* A canonical successor must have precisely these three possible byte
 * differences: two bytes of revision and the selected row's status. */
static unsigned transition64(void)
{
    unsigned row=0,n=revision64()+1;
    if (n>65535 || NEXT64[10]+256u*NEXT64[11]!=n) return 0;
    for (unsigned i=0;i<512;++i) {
        if (i==10 || i==11 || RAW[i]==NEXT64[i]) continue;
        if (row || i<81 || i>225 || (i-81)%48 || RAW[i]!=1 || NEXT64[i]!=2) return 0;
        row=1+(i-81)/48;
    }
    return row;
}
#ifdef PAIR65
#include "pair65.h"
#endif
static int scan64(unsigned d,History *h)
{
#ifdef PAIR65
    *h=(History){0};
    if (d<1 || d>2 || !media64(d+2)) return -1;
#else
    *h=(History){0,0,0};
#endif
    if (!media64(d) || !read_sector(d-1,1,0,RAW) ||
        !read_sector(d-1,2,0,RAW+512) || project63(RAW,d,GRANT)<0) return -1;
#ifdef PAIR65
    if (!against65(d,1,RAW,h)) return -1;
#endif
    for (unsigned i=0;i<4;++i) {
        if (!read_sector(d-1,3+2*i,0,NEXT64) ||
            !read_sector(d-1,4+2*i,0,NEXT64+512)) return -1;
#ifdef PAIR65
        if (!against65(d,3+2*i,NEXT64,h)) return -1;
#endif
        if (empty64(NEXT64) && empty64(NEXT64+512)) continue;
        if (i!=h->count) return -1;
        unsigned row=transition64();
        if (!row) return -1;
        if (empty64(NEXT64+512)) {
            h->tail=row;
            continue;
        }
        for (unsigned j=0;j<512;++j)
            if ((NEXT64[j]^NEXT64[j+512])!=255) return -1;
        copy64(RAW,NEXT64,1024);
        h->order=h->order*8+row;
        ++h->count;
    }
    return project63(RAW,d,GRANT);
}

/* The sole ATA data-out path. Derive the target from the verified
 * prefix. Re-identify, require the exact blank destination, write one
 * sector, flush it and check every byte before continuing. */
static int put64(unsigned d,History h,unsigned seal)
{
#ifdef PAIR65
    unsigned p=d>2?0x170:0x1f0;
    if (h.count>=4 || h.phase>3 || seal!=(h.phase>=2) ||
        (d>2)!=(h.phase==1 || h.phase==2) || !media64(d)) return 0;
#else
    unsigned p=0x1f0;
    if (h.count>=4 || seal>1 || !!h.tail!=seal || !media64(d)) return 0;
#endif
    unsigned lba=3+2*h.count+seal;
    const byte *data=WANT64+512*seal;
    if (lba<3 || lba>10 || !read_sector(d-1,lba,0,IO64) || !empty64(IO64)) return 0;
#ifdef PAIR65
    out(p+6,(d&1)?0xe0:0xf0);
#else
    out(p+6,d==1?0xe0:0xf0);
#endif
    for (unsigned i=0;i<4;++i) (void)in(p+0x206);
    if (!ready(p,0)) return 0;
    out(p+2,1); out(p+3,lba); out(p+4,0); out(p+5,0); out(p+7,0x30);
    if (!ready(p,8)) return 0;
    unsigned n=256;
    const byte *send=data;
    __asm__ volatile ("cld; rep outsw":"+S"(send),"+c"(n):"d"((uint16_t)p):"memory");
    if (!ready(p,0)) return 0;
    out(p+7,0xe7);
    if (!ready(p,0) || !read_sector(d-1,lba,0,IO64)) return 0;
#ifdef TEST65_VERIFY
    if (h.phase+1==TEST65_VERIFY) IO64[100]^=1;
#endif
#ifdef TEST65_CUT
    if (h.phase+1==TEST65_CUT) return 0;
#endif
#ifdef TEST64_VERIFY
    if (seal+1==TEST64_VERIFY) IO64[100]^=1;
#endif
    if (!match64(IO64,data,512)) return 0;
#ifdef TEST64_CUT
    if (seal+1==TEST64_CUT) return 0;
#endif
    return 1;
}
static int save64(unsigned d,History old,unsigned row)
{
    History fresh;
    if (row<1 || row>4 || old.count>=4 || (old.tail && old.tail!=row)) return 0;
    unsigned offset=81+(row-1)*48;
    unsigned next=revision64()+1;
    if (next>65535 || RAW[offset]!=1) return 0;
    copy64(PREV64,RAW,512);
    copy64(WANT64,RAW,512);
    WANT64[offset]=2;
    WANT64[10]=(byte)next; WANT64[11]=(byte)(next>>8);
    for (unsigned i=0;i<512;++i) WANT64[512+i]=WANT64[i]^255;
    if (project63(WANT64,d,GRANT)<0) return 0;
    /* Exact order + current payload uniquely specifies every prior pair:
     * reverse each DONE step and decrement the revision. */
    if (scan64(d,&fresh)<0 || fresh.count!=old.count || fresh.order!=old.order ||
        fresh.tail!=old.tail || !match64(PREV64,RAW,512)) return 0;
#ifdef PAIR65
    if (fresh.phase!=old.phase) return 0;
    while (fresh.phase<3) {
        unsigned stage=fresh.phase;
        if (!put64(d+(stage?2:0),fresh,stage==2) || scan64(d,&fresh)<0 ||
            fresh.phase!=stage+1 || fresh.count!=old.count ||
            fresh.order!=old.order || fresh.tail!=row ||
            !match64(PREV64,RAW,512)) return 0;
    }
#else
    if (!fresh.tail) {
        if (!put64(d,fresh,0) || scan64(d,&fresh)<0 ||
            fresh.count!=old.count || fresh.order!=old.order ||
            fresh.tail!=row || !match64(PREV64,RAW,512)) return 0;
    }
#endif
    if (!put64(d,fresh,1) || scan64(d,&fresh)<0 ||
        fresh.count!=old.count+1 || fresh.order!=old.order*8+row ||
        fresh.tail || !match64(WANT64,RAW,1024)) return 0;
    return 1;
}

static void show_tail64(History h)
{
    if (!h.tail) return;
    line(19,3,14,"Unsealed change: only this task can be finished. ID:");
    number(19,60,RAW[80+(h.tail-1)*48]);
}
static int ask64(void)
{
    STATE[0]=1;
    unsigned b=key();
    STATE[0]=0;
    return b;
}
static int edit64(unsigned d,History h)
{
    /* Keep just the prior canonical payload for comparison at Y.
     * No planner data or extra record copies while the operator waits. */
    clear((byte *)GRANT,4096);
    clear(RAW+512,4096-512);
    view(d);
    line(5,3,14,"EDIT   /   A S D F choose one row. Esc locks. Nothing saved yet.   ");
    for (unsigned i=0;i<4;++i) VGA[80*(14+i)+1]=0xb00+"ASDF"[i];
    show_tail64(h);
    unsigned b=ask64();
    if (b==0x44) return -1;
    if (b<0x1e || b>0x21) { locked(); return 0; }
    unsigned row=b-0x1d,at=80+48*(row-1),rev=revision64();
    if (rev==65535 || RAW[at+1]!=1 || (h.tail && h.tail!=row)) {
        heading("REFUSED   /   Not an eligible edit. Nothing changed.");
        return 0;
    }
    heading("REVIEW   /   Y marks this record DONE. Esc locks.");
    which(d);
    line(9,3,7,"Task ID:"); number(9,15,RAW[at]);
    line(10,3,15,(const char *)RAW+at+5);
    line(12,3,7,"Revision:"); number(12,18,rev);
    line(12,20,7,"to"); number(12,29,rev+1);
    line(14,3,14,h.tail?"Resume the interrupted change.":"Record only. The task will not run.");
#ifdef PAIR65
    line(16,3,7,"Save steps confirmed on disk:");
    number(16,34,h.phase);
    line(16,36,7,"of 4");
#endif
    b=ask64();
    if (b==0x44) return -1;
    if (b!=0x15) { locked(); return 0; }
    if (!save64(d,h,row)) return -2;
    heading("SAVED   /   One record marked DONE. No task executed.");
    which(d);
    line(9,3,7,"Task ID:"); number(9,15,RAW[at]);
    line(11,3,7,"Confirmed revision:"); number(11,29,rev+1);
    return 0;
}
