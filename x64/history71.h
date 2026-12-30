/* Supervisor-only log on the primary slave. Each sector repeats the
 * exact event prefix so that histories with converging states cannot
 * be spliced. Neither rule selection nor keyboard state is serialized. */
#define LIMIT71 24u
typedef struct { byte job, seq, signal, answer; } Entry71;
typedef struct { Entry71 items[LIMIT71]; unsigned sectors; } Log71;
_Static_assert(sizeof(Entry71)==4,"event width");

static int media71(void)
{
    const char *id="AXIOM71-EVNT-0000001";
    if (!read_sector(1,0,1,IO) || word(IO+120)!=2048 || word(IO+122)) return 0;
    for (unsigned i=0;i<20;++i) if (IO[20+(i^1)]!=id[i]) return 0;
    for (unsigned i=0;i<40;++i)
        if (IO[54+(i^1)]!=(i<13?"QEMU HARDDISK"[i]:' ')) return 0;
    if (!read_sector(1,0,0,IO)) return 0;
    for (unsigned i=0;i<512;++i)
        if (IO[i]!=(i<20?id[i]:i<44?" DISPOSABLE QEMU ONLY 71"[i-20]:0)) return 0;
    return 1;
}
static void sector71(const Log71 *h,unsigned pos)
{
    unsigned n=pos/2+1;
    zero(NEXT,512);
    copy(NEXT,(const byte *)"AX71EVNT",8);
    NEXT[8]=n;
    /* No meaningful byte or its inverse may equal a blank byte.
     * In particular a missing signal must not decode to VERIFIED. */
    for (unsigned i=0;i<4*n;++i) NEXT[9+i]=1+((const byte *)h->items)[i];
    NEXT[511]=0x71;
    if (pos&1) for (unsigned i=0;i<512;++i) NEXT[i]^=255;
}

/* Load a prefix once. All later scans compare the entire volume to
 * the cached prefix, including the unused tail and any pending input. */
static int scan71(Log71 *h,int load)
{
    struct state jobs[2]={{-1,UNKNOWN},{-1,UNKNOWN}};
    if (!media71() || h->sectors>2*LIMIT71) return 0;
    for (unsigned pos=0;pos<2*LIMIT71;++pos) {
        if (!read_sector(1,pos+1,0,IO)) return 0;
        if (blank(IO,512)) {
            if (pos<h->sectors) return 0;
            continue;
        }
        if (load) {
            if (pos!=h->sectors) return 0;
            ++h->sectors;
            if (!(pos&1)) {
                for (unsigned k=0;k<4;++k)
                    ((byte *)&h->items[pos/2])[k]=IO[9+4*(pos/2)+k]-1;
            }
        } else if (pos>=h->sectors) return 0;
        if (!(pos&1)) {
            Entry71 e=h->items[pos/2];
            if (e.job>1 || e.seq>9 || e.signal>3) return 0;
            struct state *j=&jobs[e.job];
            int a=triage_step(j,e.seq,e.signal);
            if (a<0 || e.answer!=8*j->level+a) return 0;
        }
        sector71(h,pos);
        if (!same(IO,NEXT,512)) return 0;
    }
    return 1;
}
static int append71(Log71 *h,unsigned pos)
{
    if (pos>=2*LIMIT71 || pos!=h->sectors || !scan71(h,0)) return 0;
    sector71(h,pos);
    unsigned lba=pos+1,p=0x1f0;
    if (!media71() || !read_sector(1,lba,0,IO) || !blank(IO,512)) return 0;
    out(p+6,0xf0);
    for (unsigned i=0;i<4;++i) (void)in(p+0x206);
    if (!ready(p,0)) return 0;
    out(p+2,1); out(p+3,lba); out(p+4,0); out(p+5,0); out(p+7,0x30);
    if (!ready(p,8)) return 0;
    const byte *src=NEXT;
    unsigned n=256;
    __asm__ volatile ("cld; rep outsw":"+S"(src),"+c"(n):"d"((uint16_t)p):"memory");
    if (!ready(p,0)) return 0;
    out(p+7,0xe7);
    if (!ready(p,0) || !read_sector(1,lba,0,IO)) return 0;
#ifdef TEST71_CUT
    if (pos%2+1==TEST71_CUT) return 0;
#endif
#ifdef TEST71_VERIFY
    if (pos%2+1==TEST71_VERIFY) IO[21]^=1;
#endif
    if (!same(IO,NEXT,512)) return 0;
    ++h->sectors;
    return scan71(h,0);
}
static int save71(Log71 *h,unsigned count,Entry71 e)
{
    if (count>=LIMIT71 || count!=h->sectors/2) return 0;
    if (h->sectors&1) {
        if (!same((byte *)&h->items[count],(byte *)&e,4)) return 0;
    } else {
        h->items[count]=e;
        if (!append71(h,2*count)) return 0;
    }
    return append71(h,2*count+1);
}
