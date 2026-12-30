/* The primary master is a removable archive, never the rule drive.
 * Its two sectors contain an entire canonical prefix, not worker code,
 * selections, keyboard state, delivery authority or pending writes. */
static int medium75(void)
{
#ifdef SHIFT76
    return medium76(0,"AXIOM76-SAFE-0000001");
#else
    const char *id="AXIOM75-SAFE-0000001";
    const char *mark=" DISPOSABLE QEMU ONLY 75";
    if (!read_sector(0,0,1,IO) || word(IO+120)!=2048 || word(IO+122)) return 0;
    for (unsigned i=0;i<20;++i) if (IO[20+(i^1)]!=id[i]) return 0;
    for (unsigned i=0;i<40;++i)
        if (IO[54+(i^1)]!=(i<13?"QEMU HARDDISK"[i]:' ')) return 0;
    if (!read_sector(0,0,0,IO)) return 0;
    for (unsigned i=0;i<512;++i)
        if (IO[i]!=(i<20?id[i]:i<44?mark[i-20]:0)) return 0;
    return 1;
#endif
}
static void frame75(const Log72 *h,unsigned seal)
{
    sector72(h,h->sectors-STEPS72);
#ifdef SHIFT76
    copy(NEXT,(const byte *)"AX76SAFE",8);
    NEXT[511]=0x76;
#else
    copy(NEXT,(const byte *)"AX75SAFE",8);
    NEXT[511]=0x75;
#endif
    if (seal) for (unsigned i=0;i<512;++i) NEXT[i]^=255;
}

/* -1 on disagreement or a gap. A lone payload can be finished only by
 * re-reading a complete matching source pair in backup mode. */
static int capsule75(Log72 *h)
{
    if (!medium75()) return -1;
    int n=0;
    for (int i=0;i<2;++i) {
        if (!read_sector(0,1+i,0,IO)) return -1;
        if (blank(IO,512)) continue;
        if (i!=n) return -1;
        frame75(h,i);
        if (!same(NEXT,IO,512)) return -1;
        ++n;
    }
    return n;
}

static int load75(Log72 *h)
{
    if (!medium75() || !read_sector(0,1,0,IO)) return 0;
    unsigned n=IO[8];
    if (!n || n>LIMIT72) return 0;
    h->sectors=n*STEPS72;
    for (unsigned i=0;i<4*n;++i) ((byte *)h->items)[i]=IO[9+i]-1;
    return capsule75(h)==2;
}

/* Check an exact suffix. No occupied target sector is ever replaced.
 * After any proper nonempty suffix, the first payload is still missing:
 * scan72 refuses a hole instead of opening a shorter operational prefix. */
static int suffix75(const Log72 *h)
{
    if (!media72(1) || !media72(2)) return -1;
    int used=0;
    for (unsigned pos=0;pos<STEPS72*LIMIT72;++pos) {
        if (!read_sector(1+pos%2,1+pos/2,0,IO)) return -1;
        if (blank(IO,512)) {
            if (used && pos<h->sectors) return -1;
        } else {
            if (pos>=h->sectors) return -1;
            sector72(h,pos);
            if (!same(IO,NEXT,512)) return -1;
            ++used;
        }
    }
    return used;
}

static int put75(unsigned unit,unsigned lba)
{
    if (unit>2 || !lba || lba>(unit?2*LIMIT72:2)) return 0;
    if (!(unit?media72(unit):medium75()) ||
        !read_sector(unit,lba,0,IO) || !blank(IO,512)) return 0;
    unsigned p=unit==2?0x170:0x1f0;
    out(p+6,unit==1?0xf0:0xe0);
    for (unsigned i=0;i<4;++i) (void)in(p+0x206);
    if (!ready(p,0)) return 0;
    out(p+2,1);out(p+3,lba);out(p+4,0);out(p+5,0);out(p+7,0x30);
    if (!ready(p,8)) return 0;
    const byte *src=NEXT;
    unsigned n=256;
    __asm__ volatile ("cld; rep outsw":"+S"(src),"+c"(n):"d"((uint16_t)p):"memory");
    if (!ready(p,0)) return 0;
    out(p+7,0xe7);
    return ready(p,0) && read_sector(unit,lba,0,IO) && same(IO,NEXT,512);
}

static int transfer75(Log72 *h,int backup,int done)
{
    int total=backup?2:(int)h->sectors;
    for (;done<total;++done) {
        if (backup) {
            if (!scan72(h,0) || capsule75(h)!=done) return 0;
            frame75(h,done);
            if (!put75(0,1+done)) return 0;
        } else {
            if (capsule75(h)!=2 || suffix75(h)!=done) return 0;
            unsigned pos=total-done-1;
            sector72(h,pos);
            if (!put75(1+pos%2,1+pos/2)) return 0;
        }
#ifdef TEST75_CUT
        if (done+1==TEST75_CUT) return 0;
#endif
    }
    return capsule75(h)==2 && scan72(h,0);
}

static int archive75(void)
{
    erase68();
    heading68("RECOVERY   /   One operation per boot");
    text(6,2,7,"F5   Back up a complete pair to an unused archive");
    text(8,2,7,"F6   Restore to blank media or finish this restore");
    text(10,2,7,"F7   Compare only        F10   Stop");
    text(14,2,14,"Check the archive separately. An intact copy can be outdated.");
    unsigned k=key(1);
    int backup=k==0x3f;
    if (!backup && k!=0x40 && k!=0x41) return stop68("Cancelled.");
    Log72 h={0};
    if (backup) {
        if (!scan72(&h,1) || !h.sectors || h.sectors%STEPS72)
            return stop68("Need a complete nonempty source pair.");
    } else if (!load75(&h)) return stop68("Archive refused.");
    struct state jobs[2]={{-1,UNKNOWN},{-1,UNKNOWN}};
    for (unsigned i=0;i<h.sectors/STEPS72;++i) {
        Entry72 e=h.items[i];
        if (e.job>1 || e.signal>3 || !forward74(jobs[e.job].seq,e.seq))
            return stop68("Invalid archive history.");
        struct state *j=jobs+e.job;
        int action=triage_step(j,e.seq,e.signal);
        if (action<0 || e.answer!=8*j->level+action)
            return stop68("Invalid archive history.");
    }
    if (k==0x41) return stop68(scan72(&h,0) && capsule75(&h)==2?
        "Match. Freshness not established.":"Mismatch. Preserve all media.");
    int done=backup?capsule75(&h):suffix75(&h);
    if (done<0) return stop68("Target refused. Preserve all media.");
    if (done==(backup?2:(int)h.sectors))
        return stop68("Already complete. No writes.");
#ifdef CLEAN75
    /* Keep only the validated stack snapshot across an unbounded wait.
     * The transfer still re-reads both sides after a fresh confirmation. */
    erase68();
#endif
    heading68(backup?"BACKUP   /   Seal the incident records on the archive?":
                     "RESTORE   /   Rebuild both working volumes from this archive?");
    text(5,2,7,"Events:          Sectors already present:");
    num(5,13,h.sectors/STEPS72);
    num(5,46,done);
    for (unsigned i=0;i<2;++i) {
        job74(7+i*2,i,jobs[i].seq);
        text(7+i*2,29,11,level70(jobs[i].level));
    }
    text(12,2,14,"An older archive may hide work. Verify custody before proceeding.");
#ifdef SHIFT76
    text(18,2,14,"Incident pair only. Reconcile mailbox separately. Shift:");
    for (unsigned i=0;i<8;++i) VGA[18*80+59+i]=0xe00|LABEL76[i];
#endif
    text(15,2,7,"Y confirms this transfer. Any other key cancels.");
    if ((in(0x64)&1) || key(2)!=Y) return stop68("Cancelled.");
    if (!transfer75(&h,backup,done)) return stop68("Unresolved. Reboot recovery and compare.");
    return stop68(backup?"Backup verified. Detach the archive.":
                         "Restore verified. Reboot and compare.");
}
