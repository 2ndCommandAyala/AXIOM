/* A retained compiler is bytecode, never native executable memory.
 * Steps 1 and 2 are self builds, 3 translates one line, 4 is boot only.
 * This reuses phase 3 and its deadline for every post-approval task. */
#define MODE69 BUTTON[6]
#define LIVE69 (S+3072)
#define RETURN69 ((byte *)0x116000)
#define LINE69 (S+1536)
#define NORMAL69 (S+1664)
#define SENT69 BUTTON[7]
#define ROUND69 BUTTON[8]

static int safe69(void)
{
    unsigned n=SIZE68;
    return STAMP68==0x6832 && snapshot68() && same(BUILD(3),BUILD(4),656)
        && agrees68(S,n,BUILD(3)) && !same(BUILD(3),BUILD(0),656);
}
static int bound69(void)
{
    return safe69() && same(BUILD(3),LIVE69,656);
}
static int start69(unsigned mode,const byte *src,unsigned n)
{
    if (!n || n>CAP || !intact68() || mode<1 || mode>4 ||
        (mode<4 && !bound69())) return stop68("Review binding lost.");
    zero(RETURN69,4096);
    PACKET[4]=(byte)n; PACKET[5]=(byte)(n>>8);
    copy(PACKET+10,src,n);
    MODE69=mode;
    if (!++SUBMISSIONS) return stop68("Limit reached.");
    return 1;
}
static int trial69(unsigned event,unsigned m)
{
    const char *msg="Two self builds matched.";
    unsigned mode=MODE69;
    if (event==7) {
        if (mode || !safe69() || word(PACKET+4)!=SIZE68 ||
            !same(PACKET+10,S,SIZE68)) return stop68("Invalid or unchanged candidate.");
        heading68("BUILT   /   Checked translation only. No trial yet.");
        text(5,2,7,"F9   Review an isolated compiler trial. Other keys stop.");
        if (in(0x64)&1 || key(4)!=0x43) return stop68("Trial cancelled.");
        heading68("TRIAL   /   Y runs this compiler to rebuild itself twice.");
        text(5,2,7,"It will also translate lines you enter. No installation.");
        text(8,2,7,"Slot:       Source bytes:        Candidate bytes:");
        num(8,8,SLOT68); num(8,30,SIZE68); num(8,56,word(BUILD(3)));
        if (in(0x64)&1 || key(5)!=Y) return stop68("Trial cancelled.");
        copy(LIVE69,BUILD(3),656);
        ROUND69=0;
        return start69(1,S,SIZE68);
    }
    if (!mode || mode>4 || !intact68() || (mode<4 && !bound69()))
        return stop68("Review binding lost.");
    unsigned length=mode<=2?SIZE68:SENT69;
    if (!length || length>(mode<=2?CAP:LIMIT) ||
        word(PACKET+4)!=length || !same(PACKET+10,mode<=2?S:LINE69,length))
        return stop68("Input changed.");
    if (event!=8 || !m || m>640) {
        if (mode<4) {msg="Candidate stopped. No retry.";goto fallback;}
        if (event!=8 || m) return stop68("Original failed.");
        zero(RETURN69,4096);
        msg="Original refused the input.";
    } else if (mode<=2) {
        if (m!=word(BUILD(3)) || !same(RETURN69,BUILD(3)+2,m)) {
            msg="Rebuild differed. No retry.";
            goto fallback;
        }
        copy(LIVE69+2,RETURN69,m);   /* next task uses actual rebuild */
        ROUND69=mode;
        if (mode==1) return start69(2,S,SIZE68);
        zero(RETURN69,4096);
        mode=3;
    } else {
        /* Check a fresh output against the approved grammar, not against
         * another invocation of the same compiler. Only trials accept
         * commas as whitespace. Never pass normalized input to a worker. */
        for (unsigned i=0;i<length;++i)
            NORMAL69[i]=(mode==3 && LINE69[i]==',')?' ':LINE69[i];
        for (unsigned j=m;j;--j) RETURN69[j+1]=RETURN69[j-1];
        RETURN69[0]=(byte)m; RETURN69[1]=(byte)(m>>8);
        zero(RETURN69+2+m,4096-2-m);
        if (!agrees68(NORMAL69,length,RETURN69)) {
            if (mode==4) return stop68("Invalid original output.");
            msg="Wrong translation. No retry.";
            goto fallback;
        }
        msg="Translation checked. Not executed.";
    }
    goto prompt;
fallback:
    erase68();
    mode=4;
    ROUND69=0;
prompt:
    MODE69=mode;
    SENT69=0;
    zero(LINE69,256);
    unsigned n=0;
    for (;;) {
        heading68(mode==3?"TRIAL ACTIVE   /   Self builds: 2":"BOOT ONLY   /   Candidate unavailable");
        text(5,2,14,msg);
        if (word(RETURN69)) {
            const char *hex="0123456789ABCDEF";
            text(7,2,7,"Last output (bytes):       First 16 bytes or fewer:");
            num(7,26,word(RETURN69));
            for (unsigned i=0;i<word(RETURN69) && i<16;++i) {
                byte c=RETURN69[2+i];
                VGA[80*9+2+3*i]=0xf00+hex[c>>4];
                VGA[80*9+3+3*i]=0xf00+hex[c&15];
            }
        }
        text(12,2,11,"Enter a new expression. Enter translates only. Esc clears.");
        for (unsigned i=0;i<n;++i) VGA[80*14+2+i]=0x1f00+(LINE69[i]==9?26:LINE69[i]);
        VGA[80*14+2+n]=0x1f5f;
        text(18,2,7,mode==3?"Comma separates operands. F4 discards the candidate.":"Only the original compiler is available until restart.");
        text(20,2,7,"F10   Stop and erase trial data");
        RESULT68=n;
        unsigned k=key(mode==3?6:7);
        if (k==STOP) return stop68("Session ended.");
        if (mode==3 && k==0x3e) {msg="Manual rollback.";goto fallback;}
        if (k==1) {zero(LINE69,LIMIT); n=0;continue;}
        if (k==14) {if (n) LINE69[--n]=0;continue;}
        if (k==28) {
            if (!n) continue;
            SENT69=n;
            return start69(mode,LINE69,n);
        }
        byte c=k==51?',':k>=256?0:character(k);
        if (!c || n==LIMIT) return stop68("Input refused.");
        LINE69[n++]=c;
    }
}
