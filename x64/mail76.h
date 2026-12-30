/* Two local roles. The published prefix contains only notice tuples.
 * Committed = exact payload followed by its inverse. The receiver can
 * only append acceptance; UART traffic alone cannot create evidence. */
typedef struct { byte job, id, action; } Notice76;
typedef struct { Notice76 item[LIMIT72]; unsigned used,total; } Box76;
_Static_assert(sizeof(Notice76)==3,"wire tuple");
#ifdef PEER76
#define PORT76 0
#else
#define PORT76 3
#endif

static int mailbox76(void)
{
    return medium76(PORT76,"AXIOM76-MAIL-0000001");
}

static void block76(const Box76 *b,unsigned pos)
{
    unsigned n=1+pos/6,stage=pos%6/2;
    zero(NEXT,512);
    copy(NEXT,(const byte *)(stage==0?"AX76SEND":stage==1?"AX76TAKE":"AX76RCPT"),8);
    copy(NEXT+8,LABEL76,8);
    NEXT[16]=n;
    for (unsigned i=0;i<3*n;++i) NEXT[17+i]=1+((const byte *)b->item)[i];
    NEXT[511]=0x76;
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
    if (!mailbox76()) return 0;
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
        block76(b,pos);
        if (!same(IO,NEXT,512)) return 0;
        ++b->used;
    }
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

static int write76(Box76 *b,Log72 *h)
{
    unsigned pos=b->used;
    if (pos>=6*b->total || (pos%6/2==1)!=(PORT76==0)) return 0;
    if (!stable76(b,h) || !mailbox76() ||
        !read_sector(PORT76,pos+1,0,IO) || !blank(IO,512)) return 0;
    block76(b,pos);
    unsigned p=PORT76?0x170:0x1f0;
    out(p+6,PORT76?0xf0:0xe0);
    for (unsigned i=0;i<4;++i) (void)in(p+0x206);
    if (!ready(p,0)) return 0;
    out(p+2,1);out(p+3,pos+1);out(p+4,0);out(p+5,0);out(p+7,0x30);
    if (!ready(p,8)) return 0;
    const byte *src=NEXT;
    unsigned n=256;
    __asm__ volatile ("cld; rep outsw":"+S"(src),"+c"(n):"d"((uint16_t)p):"memory");
    if (!ready(p,0)) return 0;
    out(p+7,0xe7);
    if (!ready(p,0) || !read_sector(PORT76,pos+1,0,IO) || !same(IO,NEXT,512)) return 0;
#ifdef TEST76_CUT
    if (pos%6+1==TEST76_CUT) return 0;
#endif
    ++b->used;
    return stable76(b,h);
}

static void serial76(void)
{
    out(0x3fb,0x80);out(0x3f8,1);out(0x3f9,0);
    out(0x3fb,3);out(0x3f9,0);out(0x3fc,3);out(0x3fa,7);
}
static int reply76(const Box76 *b,int send)
{
    unsigned rank=b->used/6;
    if (b->used%6<4 || rank>=b->total) return 0;
    byte frame[16]={'A','X','7','6'};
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
        else if (in(0x3f8)!=frame[i]) return 0;
    }
    return send || !(in(0x3fd)&0x1f);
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
        zero(IO,1024);
        heading68(h?"OUTBOX   /   local simulation":"RECIPIENT   /   local simulation");
        show76(&b);
        text(13,2,11,msg);
        text(15,2,7,offer?"T   Review one offer":accept?"R   Review acceptance":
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
        if (h && receive) serial76();  /* reject frames preceding this review */
        heading68(offer?"OFFER   /   Write one local request?":
                  accept?"ACCEPT   /   Commit one simulated acceptance?":
                  h?"RECEIPT   /   Obtain reply now. Then Y to record.":
                    "REPLY ONLY   /   No new acceptance.");
        show76(&b);
        text(15,2,14,"Y confirms this item only. Esc cancels. F10 stops.");
        if (in(0x64)&1) return stop68("Busy keyboard.");
        k=key(15);
        if (k==STOP) return stop68("Session ended.");
        if (h && k==0x3e) return 2;
        if (k!=Y) {msg="Cancelled. Nothing armed.";continue;}
        if (!stable76(&b,h)) return stop68("Review changed. Reconcile first.");
        if (h && receive && !reply76(&b,0)) {
            serial76();
            msg="No matching reply. No receipt written.";
            continue;
        }
        if (!receive || h) {
            do {
                if (!write76(&b,h)) return stop68("Handoff unresolved. Reconcile first.");
            } while (b.used%2);
        }
        if (!h) {
            if (!stable76(&b,h)) return stop68("Review changed. Reconcile first.");
            msg=reply76(&b,1)?"Reply emitted. Not a sender receipt.":"No reply. Acceptance retained.";
        } else msg=offer?"Offer committed. No receipt yet.":"Receipt committed against acceptance.";
    }
}
