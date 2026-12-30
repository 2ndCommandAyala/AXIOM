/* Included by the two role-specific builds of the checked work journal.
 * Only a complete, reconstructed shift can stand behind a local acceptance.
 * One batch, not one write per notice. No delivery effect. */
enum { OFFER83=5, KNOWN83, HOLD83 };

static void evidence83(unsigned phase)
{
    byte *s=B->sector;
    clear(s,512);
    copy(s,(const byte *)(phase==1?"AX83ASK1":"AX83ACK1"),8);
    copy(s+8,B->label,8);
    copy(s+16,X,WIDTH);
    s[184]=B->manual;
    copy(s+185,B->order,10);
    for(unsigned i=0;i<256;i++) s[256+i]=255-s[i];
}

/* Order: desk intent, copy intent, desk seal, copy seal. No gaps, extra
 * records or assertions about an earlier, changed or incomplete shift. */
static int progress83(int complete_shift)
{
    int n=0;
    for(unsigned i=1;i<=MAX;i++) {
        if(i<=2) evidence83(i);
        for(unsigned u=1;u<=3;u+=2) {
            if((i==1 && !medium(u)) || !read_sector(u,i,0,B->io)) return -1;
            if(blank(B->io)) continue;
            if(!complete_shift || i>2 || (unsigned)n!=2*(i-1)+(u>>1) ||
               !equal(B->sector,B->io,512)) return -1;
            n++;
        }
    }
    return n;
}

static unsigned open83(unsigned status)
{
    if(!status) return 0;
    int n=progress83(status==COMPLETE);
    if(n<0) return 0;
    if(n==4) return KNOWN83;
#ifdef REPAIR84
    /* Blank media are never an interrupted review. Keep the exact inspected
     * frontier in supervisor memory. Never adopt a later one at confirmation. */
    if(!n || status!=COMPLETE) return HOLD83;
    B->opened=(unsigned)n;
    RAM[0x390]=(byte)n;
    return OFFER83;
#else
    if(n) return HOLD83;
#ifdef REVIEWER83
    return status==COMPLETE ? OFFER83 : HOLD83;
#else
    return status;
#endif
#endif
}

#ifdef REPAIR84
static unsigned mend84(void)
{
    unsigned n=B->opened;
    B->opened=0;
    if(n<1 || n>3 || n!=RAM[0x390] || RAM[0x23d]) return 0;
    if(X[0]!=2 || X[FRONT]!=X[N] || B->used!=2u*X[N] || !equal(X,LIVE,WIDTH)) return 0;
    for(unsigned i=n;i<4;i++) {
        if(!scan(0) || progress83(1)!=(int)i) return 0;
        evidence83(1+i/2);
        if(!write_one(i%2?3:1,1+i/2)) return 0;
    }
    return scan(0) && progress83(1)==4;
}
#elif defined(REVIEWER83)
static unsigned accept83(void)
{
    if(X[0]!=2 || X[FRONT]!=X[N] || B->used!=2u*X[N] || !equal(X,LIVE,WIDTH)) return 0;
    for(unsigned i=0;i<4;i++) {
        if(!scan(0) || progress83(1)!=(int)i) return 0;
        evidence83(1+i/2);
        if(!write_one(i%2?3:1,1+i/2)) return 0;
    }
    return scan(0) && progress83(1)==4;
}
#endif
