/* One outside disk. Never cleared here. Reserve a single reviewed attempt,
 * not a success, a delivery claim or permission to start a worker. */
static int marker92(void)
{
    byte *p=B->io;
    const char *serial="AXIOM92-MARK-0000001";
    if(!read_sector(4,0,1,p) || p[120] || p[121]!=8 || p[122] || p[123]) return 0;
    for(unsigned i=0;i<20;i++) if(p[20+(i^1)]!=serial[i]) return 0;
    for(unsigned i=0;i<40;i++) if(p[54+(i^1)]!=(i<13?"QEMU HARDDISK"[i]:' ')) return 0;
    if(!read_sector(4,0,0,p) || !equal(p,(const byte *)serial,20) ||
       !equal(p+20,(const byte *)" DISPOSABLE QEMU ONLY 92",24) ||
       !B->label[0] || !equal(p+44,B->label,8)) return 0;
    for(unsigned i=52;i<512;i++) if(p[i]) return 0;
    return 1;
}

static int witness92(unsigned reserved)
{
    byte *p=B->io;
    if(!marker92()) return 0;
    /* Sector 1 only, with a checked empty tail through the journal limit. */
    for(unsigned i=2;i<=MAX;i++) if(!read_sector(4,i,0,p) || !blank(p)) return 0;
    if(!read_sector(4,1,0,p)) return 0;
    if(!reserved) return blank(p);
    if(X[0]!=2 || X[N]!=X[FRONT] || B->used!=2u*X[N]) return 0;
    if(!equal(p,(const byte *)"AX92USE1",8) || !equal(p+8,B->label,8) ||
       !equal(p+16,X,WIDTH) || p[184]!=B->manual || !equal(p+185,B->order,10)) return 0;
    for(unsigned i=195;i<256;i++) if(p[i]) return 0;
    for(unsigned i=0;i<256;i++) if((unsigned)p[i]+p[256+i]!=255u) return 0;
    return 1;
}

static unsigned open83(unsigned status);
static unsigned open92(unsigned status)
{
    if(!status) return 0;
    int n=progress83(status==COMPLETE);
    if(n<0 || !witness92(n!=0)) return 0;
    /* No role can interpret a consumed attempt plus no ordinary records
     * as a fresh offer. Recheck the original progress before disclosure. */
    unsigned result=open83(status);
    return result && progress83(status==COMPLETE)==n && witness92(n!=0) ? result : 0;
}

static int write_one(unsigned u,unsigned lba)
{
#ifdef HOST92
    (void)u; (void)lba;
    abort();
#else
#ifdef REVIEWER83
    if((u!=1 && u!=3) || !lba || lba>2 || !witness92(1)) return 0;
#else
    if((u!=0 && u!=2) || !lba || lba>MAX || !witness92(0)) return 0;
#endif
    if(!medium(u) || !read_sector(u,lba,0,B->io) || !blank(B->io)) return 0;
    unsigned port=u<2 ? 0x1f0 : 0x170;
    out(port+6,(u&1)?0xf0:0xe0);
    return transfer92(u,lba,port);
#endif
}

#if defined(REVIEWER83) && !defined(REPAIR84)
static int accept83(void)
{
#ifdef HOST92
    abort();
#else
    if(RAM[0x23d] || X[0]!=2 || X[FRONT]!=X[N] || B->used!=2u*X[N] ||
       !equal(X,LIVE,WIDTH) || !scan(0) || progress83(1)!=0 || !witness92(0)) return 0;
    evidence83(1);
    copy(B->sector,(const byte *)"AX92USE1",8);
    for(unsigned i=0;i<8;i++) B->sector[256+i]=255-B->sector[i];
    out(0x1ee,0xe0);
    if(!transfer92(4,1,0x1e8) || !witness92(1)) return 0;
    for(unsigned i=0;i<4;i++) {
        if(!scan(0) || progress83(1)!=(int)i) return 0;
        evidence83(1+i/2);
        if(!write_one(i%2?3:1,1+i/2)) return 0;
    }
    return scan(0) && progress83(1)==4 && witness92(1);
#endif
}
#endif
