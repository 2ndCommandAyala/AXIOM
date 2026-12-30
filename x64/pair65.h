/* Pair65: d=1/2 (work); d+2 (copy). ATA units are numbered from zero.
 * The main scanner separately validates base, complement, one-row
 * transitions, revision, no holes, and no entries beyond an open tail.
 * Only that tail may differ. Never accept a committed work record
 * without its exact copy. IO64 is a supervisor-only sector buffer. */
static int against65(unsigned d,unsigned sector,const byte *work,History *h)
{
    if (!read_sector(d+1,sector,0,IO64)) return 0;
    int partial=sector!=1 && !empty64(work) && empty64(work+512);
    int same=match64(IO64,work,512);
    if (!same && (!partial || !empty64(IO64))) return 0;
    if (!read_sector(d+1,sector+1,0,IO64)) return 0;
    if (!partial) return match64(IO64,work+512,512);
    if (!same) {
        if (!empty64(IO64)) return 0;
        h->phase=1;                   /* work payload only */
    } else if (empty64(IO64)) {
        h->phase=2;                   /* both payloads */
    } else {
        for (unsigned i=0;i<512;++i)
            if ((IO64[i]^work[i])!=255) return 0;
        h->phase=3;                   /* copy sealed first */
    }
    return 1;
}
