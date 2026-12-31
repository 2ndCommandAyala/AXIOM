/* Direct virtual UART; no host relay. The sender never sees the
 * recipient's durable progress volume. The mailbox is cooperative. */
typedef struct { byte job, id, action; } Notice76;
typedef struct { Notice76 item[LIMIT72]; unsigned used,total,kept; } Box76;
_Static_assert(sizeof(Notice76)==3,"wire tuple");
#define TICKET103 (*(volatile unsigned *)0x1002a8)
#define PROGRESS103 2
#ifdef PEER76
#define PORT76 0
#else
#define PORT76 3
#endif
static int device103(unsigned unit)
{
    return medium76(unit,unit==PROGRESS103?"AXIOM03-SEEN-0000001":"AXIOM03-MAIL-0000001");
}
static void block103(const Box76 *b,unsigned pos,int own)
{
    unsigned n=1+pos/(own?2:6),stage=pos%6/2;
    zero(NEXT,512);
    copy(NEXT,(const byte *)(own?"A103SEEN":stage==0?"A103SEND":stage==1?"A103TAKE":"A103RCPT"),8);
    copy(NEXT+8,LABEL76,8);
    NEXT[16]=n;
    for (unsigned i=0;i<3*n;++i) NEXT[17+i]=1+((const byte *)b->item)[i];
    NEXT[511]=103;
    if (pos&1) for (unsigned i=0;i<512;++i) NEXT[i]^=255;
}
static int read76(Box76 *b,Log72 *h)
{
    zero((byte *)b,sizeof *b);
    if (h) {
        if (!scan72(h,0)) return 0;
        for (unsigned i=0;i<h->sectors/4;++i) {
            Entry72 e=h->items[i];
            byte action=e.answer&7;
            if (action>=OPEN) b->item[b->total++]=(Notice76){e.job,e.seq,action};
        }
    }
    if (!device103(PORT76)) return 0;
    int last[2]={-1,-1};
    for (unsigned pos=0;pos<6*LIMIT72;++pos) {
        if (!read_sector(PORT76,pos+1,0,IO)) return 0;
        if (blank(IO,512)) continue;
        if (pos!=b->used) return 0;
        unsigned rank=pos/6;
        if (pos%6==0 && !h) {
            const byte *r=IO+17+rank*3;
            Notice76 v={r[0]-1,r[1]-1,r[2]-1};
            if (v.job>1 || v.id>99 || v.id<=last[v.job] ||
                    v.action<OPEN || v.action>UPDATE) return 0;
            last[v.job]=v.id;
            b->item[b->total++]=v;
        }
        if (rank>=b->total) return 0;
        block103(b,pos,0);
        if (!same(IO,NEXT,512)) return 0;
        ++b->used;
    }
#ifdef PEER76
    /* The retained prefix may lead the shared one only while publishing
     * the current sealed offer. Force a stop on rollback across ranks. */
    if (!device103(PROGRESS103)) return 0;
    for (unsigned i=0;i<2*LIMIT72;++i) {
        if (!read_sector(PROGRESS103,i+1,0,IO)) return 0;
        if (blank(IO,512)) continue;
        if (i!=b->kept || i/2>=b->total) return 0;
        block103(b,i,1);
        if (!same(IO,NEXT,512)) return 0;
        ++b->kept;
    }
    unsigned prior=2*(b->used/6),stage=b->used%6;
    if (b->kept<prior || b->kept>prior+2) return 0;
    if (stage<2 && b->kept!=prior) return 0;
    if (stage>2 && b->kept!=prior+2) return 0;
#endif
    return 1;
}
static int bind76(Log72 *h)
{
    Box76 b;
    return read76(&b,h);
}
static int stable76(const Box76 *b,Log72 *h)
{
    Box76 check;
    return read76(&check,h) && same((const byte *)b,(const byte *)&check,sizeof check);
}
/* Sector pairs, each followed by a readback. A cut after any write
 * must always re-enter through the ordinary role and fresh review. */
static int append103(Box76 *b,Log72 *h,int own)
{
    unsigned pos=own?b->kept:b->used,unit=own?PROGRESS103:PORT76;
    unsigned rank=b->used/6;
    if (rank>=b->total || !stable76(b,h)) return 0;
    if (own) {
        if (PORT76 || b->used%6!=2 || pos/2!=rank) return 0;
    } else {
        if ((pos%6/2==1)!=(PORT76==0)) return 0;
        if (!PORT76 && b->kept!=2*(rank+1)) return 0;
    }
    if (!device103(unit) || !read_sector(unit,pos+1,0,IO) || !blank(IO,512)) return 0;
    block103(b,pos,own);
    unsigned p=unit<2?0x1f0:0x170;
    out(p+6,unit&1?0xf0:0xe0);
    for (unsigned i=0;i<4;++i) (void)in(p+0x206);
    if (!ready(p,0)) return 0;
    out(p+2,1);out(p+3,pos+1);out(p+4,0);out(p+5,0);out(p+7,0x30);
    if (!ready(p,8)) return 0;
    const byte *src=NEXT;
    unsigned n=256;
    __asm__ volatile ("cld; rep outsw":"+S"(src),"+c"(n):"d"((uint16_t)p):"memory");
    if (!ready(p,0)) return 0;
    out(p+7,0xe7);
    if (!ready(p,0) || !read_sector(unit,pos+1,0,IO) || !same(IO,NEXT,512)) return 0;
#ifdef CUT103
    unsigned at=own?3+pos%2:1+pos%6+2*(pos%6>=2);
    if (at==CUT103) return 0;
#endif
    if (own) ++b->kept; else ++b->used;
    return stable76(b,h);
}
static void serial76(void)
{
    out(0x3fb,0x80);out(0x3f8,1);out(0x3f9,0);
    out(0x3fb,3);out(0x3f9,0);out(0x3fc,3);out(0x3fa,7);
}
/* Freshness discriminator for this boot, not authentication.
 * Four header bytes, eight label bytes, rank and notice. */
static int frame103(const Box76 *b,int send,unsigned *number)
{
    unsigned rank=b->used/6;
    if (b->used%6<4 || rank>=b->total) return 0;
    byte frame[16]={(send==(PORT76!=0))?'Q':'R',103,*number,*number>>8};
    copy(frame+4,LABEL76,8);
    frame[12]=rank+1;
    copy(frame+13,(const byte *)&b->item[rank],3);
    for (unsigned i=0;i<16;++i) {
        unsigned spins=0;
        for (;;) {
            unsigned status=in(0x3fd);
            if ((status&0x1e) || ++spins==400000) return 0;
            if (status&(send?32:1)) break;
        }
        if (send) out(0x3f8,frame[i]);
        else {
            byte value=in(0x3f8);
            if (!PORT76 && (i==2 || i==3)) frame[i]=value;
            if (value!=frame[i]) return 0;
        }
    }
    if (!send && (in(0x3fd)&0x1f)) return 0;
    *number=word(frame+2);
    return *number!=0;
}
static void show76(const Box76 *b)
{
    unsigned rank=b->used/6;
    text(5,2,7,"Shift:");
    for (unsigned i=0;i<8;++i) VGA[5*80+10+i]=0xb00|LABEL76[i];
    text(7,2,7,"Offers:         Accepted:         Receipts:");
    num(7,13,(b->used+4)/6);num(7,30,(b->used+2)/6);num(7,48,rank);
    if (rank<b->total) {
        Notice76 v=b->item[rank];
        job74(10,v.job,v.id);
        text(10,29,14,action70(v.action));
        text(10,45,7,"Notice:");num(10,55,rank+1);
    }
#ifdef PEER76
    text(8,2,7,"Private seals:");num(8,17,b->kept/2);
    if (b->kept&1) text(8,23,14,"Intent only. Review to finish.");
#endif
    text(20,2,7,"Space refreshes. F10 stops. No automatic retry.");
}
static int mail76(Log72 *h)
{
    Box76 b;
    const char *msg="Nothing armed.";
    serial76();
    for (;;) {
        if (!read76(&b,h)) return stop68("Mailbox refused. Preserve all drives.");
        unsigned stage=b.used%6/2;
        int offer=h && !stage && b.used/6<b.total;
        int accept=!h && stage==1;
        int receive=stage==2;
        unsigned local=b.kept-2*(b.used/6);
        zero(IO,1024);
        heading68(h?"OUTBOX   /   local simulation":"RECIPIENT   /   local simulation");
        show76(&b);
        text(13,2,11,msg);
        text(15,2,7,offer?"T   Review one offer":
             accept?(local==2?"R   Publish prior acceptance only.":local?"R   Finish prior intent.":"R   Review acceptance"):
             receive?(h?"R   Review receipt. Acceptance exists.":"R   Reply only. Already accepted."):
             stage==1?"Await acceptance.":h?"No outstanding notices.":"Await sealed offer.");
        if (h) text(18,2,7,"Esc   Local input       F4   Drop selected rule");
        unsigned k=key(14);
        if (k==STOP) return stop68("Session ended.");
        if (h && k==1) return 1;
        if (h && k==0x3e) return 2;
        msg="Nothing armed.";
        if (!((offer && k==20) || ((accept || receive) && k==19))) continue;
        if (!stable76(&b,h)) return stop68("Review changed. Reconcile first.");
        zero(IO,1024);
        unsigned number=0;
        if (h && receive) {
            serial76();
            if (TICKET103>=65535) return stop68("Request limit. Reboot both roles.");
            number=++TICKET103;
            if (!frame103(&b,1,&number)) return stop68("Request failed. Reconcile first.");
        }
        heading68(offer?"OFFER   /   Write one local request?":
                  accept?(local==2?"PUBLISH   /   Restore prior acceptance only?":
                          local?"FINISH   /   Complete private intent?":"ACCEPT   /   Seal privately then publish?"):
                  h?"RECEIPT   /   Request sent. Obtain reply, then Y.":
                    "REPLY ONLY   /   No new acceptance.");
        show76(&b);
        text(15,2,14,"Y confirms this item only. Esc cancels. F10 stops.");
        if (in(0x64)&1) return stop68("Busy keyboard.");
        k=key(15);
        if (k==STOP) return stop68("Session ended.");
        if (h && k==0x3e) return 2;
        if (k!=Y) {msg="Cancelled. Nothing armed.";continue;}
        if (!stable76(&b,h)) return stop68("Review changed. Reconcile first.");
        if (receive) {
            if (!frame103(&b,0,&number)) {
                serial76();
                msg=h?"No matching reply. No receipt written.":"No current request. No reply.";
                continue;
            }
            if (!h) {
                msg=frame103(&b,1,&number)?"Reply emitted. Not a sender receipt.":"No reply. Acceptance retained.";
                continue;
            }
        }
        if (accept) while (b.kept<2*(b.used/6+1))
            if (!append103(&b,h,1)) return stop68("Handoff unresolved. Reconcile first.");
        do {
            if (!append103(&b,h,0)) return stop68("Handoff unresolved. Reconcile first.");
        } while (b.used%2);
        msg=offer?"Offer committed. No receipt yet.":accept?"Accepted locally. Reply on request.":
            "Receipt committed against acceptance.";
    }
}
