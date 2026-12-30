/* Supervisor-only journal. The second image adds an independent
 * copy on the secondary master; both use distinct media markers.
 * Each sector repeats the
 * exact event prefix so that histories with converging states cannot
 * be spliced. Neither rule selection nor keyboard state is serialized. */
#define LIMIT72 24u
typedef struct { byte job, seq, signal, answer; } Entry72;
typedef struct { Entry72 items[LIMIT72]; unsigned sectors; } Log72;
_Static_assert(sizeof(Entry72)==4,"event width");

#define COPIES72 2u
#define STEPS72 (2u*COPIES72)

#ifdef SHIFT76
/* Boot-scoped, outside the scratch pages erased by a policy rollback. */
#define LABEL76 ((byte *)0x1002a0)
static int medium76(unsigned unit,const char *id)
{
    if (!read_sector(unit,0,1,IO) || word(IO+120)!=2048 || word(IO+122)) return 0;
    for (unsigned i=0;i<20;++i) if (IO[20+(i^1)]!=id[i]) return 0;
    for (unsigned i=0;i<40;++i)
        if (IO[54+(i^1)]!=(i<13?"QEMU HARDDISK"[i]:' ')) return 0;
    if (!read_sector(unit,0,0,IO)) return 0;
    for (unsigned i=0;i<504;++i)
        if (IO[i]!=(i<20?id[i]:i<44?" DISPOSABLE QEMU ONLY 76"[i-20]:0)) return 0;
    for (unsigned i=504;i<512;++i)
        if (!(IO[i]>='A' && IO[i]<='Z') && !(IO[i]>='0' && IO[i]<='9')) return 0;
    if (!LABEL76[0]) copy(LABEL76,IO+504,8);
    return same(IO+504,LABEL76,8);
}
#endif
static int media72(unsigned unit)
{
    if (unit!=1 && unit!=2) return 0;
#ifdef SHIFT76
    return medium76(unit,unit==1?"AXIOM76-BASE-0000001":"AXIOM76-KEEP-0000001");
#else
#ifdef CYCLE74
    const char *id=unit==1?"AXIOM74-BASE-0000001":"AXIOM74-KEEP-0000001";
    const char *mark=" DISPOSABLE QEMU ONLY 74";
#elif defined(UNIQUE73)
    const char *id=unit==1?"AXIOM73-BASE-0000001":"AXIOM73-KEEP-0000001";
    const char *mark=" DISPOSABLE QEMU ONLY 73";
#else
    const char *id=unit==1?"AXIOM72-BASE-0000001":"AXIOM72-KEEP-0000001";
    const char *mark=" DISPOSABLE QEMU ONLY 72";
#endif
    if (!read_sector(unit,0,1,IO) || word(IO+120)!=2048 || word(IO+122)) return 0;
    for (unsigned i=0;i<20;++i) if (IO[20+(i^1)]!=id[i]) return 0;
    for (unsigned i=0;i<40;++i)
        if (IO[54+(i^1)]!=(i<13?"QEMU HARDDISK"[i]:' ')) return 0;
    if (!read_sector(unit,0,0,IO)) return 0;
    for (unsigned i=0;i<512;++i)
        if (IO[i]!=(i<20?id[i]:i<44?mark[i-20]:0)) return 0;
    return 1;
#endif
}
static void sector72(const Log72 *h,unsigned pos)
{
    unsigned n=pos/STEPS72+1;
    zero(NEXT,512);
#ifdef SHIFT76
    copy(NEXT,(const byte *)((pos&1)?"AX76KEEP":"AX76EVNT"),8);
    copy(NEXT+480,LABEL76,8);
#elif defined(CYCLE74)
    copy(NEXT,(const byte *)((pos&1)?"AX74KEEP":"AX74EVNT"),8);
#elif defined(UNIQUE73)
    copy(NEXT,(const byte *)((pos&1)?"AX73KEEP":"AX73EVNT"),8);
#else
    copy(NEXT,(const byte *)((pos&1)?"AX72KEEP":"AX72EVNT"),8);
#endif
    NEXT[8]=n;
    /* No meaningful byte or its inverse may equal a blank byte.
     * In particular a missing signal must not decode to VERIFIED. */
    for (unsigned i=0;i<4*n;++i) NEXT[9+i]=1+((const byte *)h->items)[i];
#ifdef SHIFT76
    NEXT[511]=0x76;
#elif defined(CYCLE74)
    NEXT[511]=0x74;
#elif defined(UNIQUE73)
    NEXT[511]=0x73;
#else
    NEXT[511]=0x72;
#endif
    if ((pos/COPIES72)&1) for (unsigned i=0;i<512;++i) NEXT[i]^=255;
}

/* Load a prefix once. All later scans compare the entire volume to
 * the cached prefix, including the unused tail and any pending input. */
static int scan72(Log72 *h,int load)
{
    struct state jobs[2]={{-1,UNKNOWN},{-1,UNKNOWN}};
    for (unsigned unit=1;unit<=COPIES72;++unit)
        if (!media72(unit)) return 0;
    if (h->sectors>STEPS72*LIMIT72) return 0;
    /* Interleave the two drives: primary payload, keeper payload,
     * primary seal, keeper seal. The first blank ends the prefix.
     * Only the first payload can introduce data. All remaining copies
     * must reproduce the expected bytes, even in an unfinished event. */
    for (unsigned pos=0;pos<STEPS72*LIMIT72;++pos) {
        if (!read_sector(1+pos%COPIES72,pos/COPIES72+1,0,IO)) return 0;
        if (blank(IO,512)) {
            if (pos<h->sectors) return 0;
            continue;
        }
        if (load) {
            if (pos!=h->sectors) return 0;
            ++h->sectors;
            if (!(pos%STEPS72)) {
                for (unsigned k=0;k<4;++k)
                    ((byte *)&h->items[pos/STEPS72])[k]=IO[9+4*(pos/STEPS72)+k]-1;
            }
        } else if (pos>=h->sectors) return 0;
        if (!(pos%STEPS72)) {
            Entry72 e=h->items[pos/STEPS72];
#ifdef CYCLE74
            if (e.job>1 || e.signal>3 || !forward74(jobs[e.job].seq,e.seq)) return 0;
#else
            if (e.job>1 || e.seq>9 || e.signal>3) return 0;
#endif
            struct state *j=&jobs[e.job];
#ifdef UNIQUE73
            // A repeated or older ID can never own a sector in this format.
            if (e.seq<=j->seq) return 0;
#endif
            int a=triage_step(j,e.seq,e.signal);
            if (a<0 || e.answer!=8*j->level+a) return 0;
        }
        sector72(h,pos);
        if (!same(IO,NEXT,512)) return 0;
    }
    return 1;
}
static int append72(Log72 *h,unsigned pos)
{
    if (pos>=STEPS72*LIMIT72 || pos!=h->sectors || !scan72(h,0)) return 0;
    sector72(h,pos);
    unsigned lba=pos/COPIES72+1,unit=1+pos%COPIES72;
    unsigned p=unit==1?0x1f0:0x170;
    if (!media72(unit) || !read_sector(unit,lba,0,IO) || !blank(IO,512)) return 0;
    out(p+6,unit==1?0xf0:0xe0);
    for (unsigned i=0;i<4;++i) (void)in(p+0x206);
    if (!ready(p,0)) return 0;
    out(p+2,1); out(p+3,lba); out(p+4,0); out(p+5,0); out(p+7,0x30);
    if (!ready(p,8)) return 0;
    const byte *src=NEXT;
    unsigned n=256;
    __asm__ volatile ("cld; rep outsw":"+S"(src),"+c"(n):"d"((uint16_t)p):"memory");
    if (!ready(p,0)) return 0;
    out(p+7,0xe7);
    if (!ready(p,0) || !read_sector(unit,lba,0,IO)) return 0;
#ifdef TEST72_CUT
    if (pos%STEPS72+1==TEST72_CUT) return 0;
#endif
#ifdef TEST72_VERIFY
    if (pos%STEPS72+1==TEST72_VERIFY) IO[21]^=1;
#endif
    if (!same(IO,NEXT,512)) return 0;
    ++h->sectors;
    return scan72(h,0);
}
static int save72(Log72 *h,unsigned count,Entry72 e)
{
    if (count>=LIMIT72 || count!=h->sectors/STEPS72) return 0;
    if (h->sectors%STEPS72 && !same((byte *)&h->items[count],(byte *)&e,4)) return 0;
    h->items[count]=e;
    while (h->sectors<(count+1)*STEPS72)
        if (!append72(h,h->sectors)) return 0;
    return 1;
}
