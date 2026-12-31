/* Original-only recovery medium. No dispatcher, compiler or rule selection.
 * Never reached as a fallback from a failed operating boot. */
static void inspect104(const Log72 *log,const Box76 *box,int review)
{
    unsigned n=log->sectors/4,t=log->sectors%4;
    unsigned u=box->used,phase=u%6;
    heading68(review?"START ORIGINAL   /   Keep the displayed records?":
                     "INSPECT   /   No grants or writes");
    text(4,2,7,"Shift:");
    for (unsigned i=0;i<8;++i) VGA[4*80+10+i]=0xb00|LABEL76[i];
    text(5,2,7,"Complete events:         Proposals:         Pending sectors:");
    num(5,19,n);num(5,39,box->total);num(5,63,t);
    if (t) {
        Entry72 e=log->items[n];
        text(7,2,14,"Pending input. Not committed. F7 after selection to review.");
        job74(8,e.job,e.seq);
        text(8,29,7,e.signal==VERIFIED?"VERIFIED":e.signal==FINISHED?"FINISHED (unverified)":level70(e.signal));
    } else text(7,2,7,"No pending input.");
    text(10,2,7,"Offers:         Accepted:         Receipts:");
    num(10,13,(u+4)/6);num(10,30,(u+2)/6);num(10,48,u/6);
    text(12,2,11,phase==1?"Incomplete offer.":phase==2?"Offer sealed. Await peer.":
        phase==3?"Incomplete peer publication.":phase==4?"Acceptance visible. Need fresh reply.":
        phase==5?"Incomplete receipt. Need fresh reply.":
        u/6==box->total?"No outstanding proposal.":"Unsent proposal.");
    if (u/6<box->total) {
        Notice76 v=box->item[u/6];
        job74(13,v.job,v.id);
        text(13,29,7,action70(v.action));
        text(13,45,7,"Notice:");num(13,55,u/6+1);
    }
    text(15,2,14,"Peer private progress unknown. Counts do not prove freshness.");
    text(17,2,7,"No compiler. No selected rule. No automatic retry.");
    text(20,2,14,review?"Y selects original only. Esc withdraws. F10 stops.":
                          "F8 reviews original policy. Space reloads. F10 stops.");
}
__attribute__((section(".text.entry")))
int boot61(unsigned event,unsigned result)
{
    if (event || result) return stop68("Invalid recovery entry.");
    zero(LABEL76,12);
    for (;;) {
        Log72 h={0};
        Box76 box;
        if (!scan72(&h,1) || !read76(&box,&h))
            return stop68("Recovery refused. Preserve all drives.");
        inspect104(&h,&box,0);
        unsigned k=key(1);
        if (k==STOP) return stop68("Session ended.");
        if (k!=0x42) continue;
        if (!stable76(&box,&h)) return stop68("Review changed. Reconcile first.");
        inspect104(&h,&box,1);
        if (in(0x64)&1) return stop68("Busy keyboard.");
        k=key(2);
        if (k==STOP) return stop68("Session ended.");
        if (k!=Y) continue;
        if (!stable76(&box,&h)) return stop68("Review changed. Reconcile first.");
        return operate70(0,"Original selected.");
    }
}
