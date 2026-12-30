/* Read-only build desk. No user mapping for the disk cache or products.
 * Compile a single reviewed document per boot; never dispatch phase 5. */
#define BUILD(i) ((byte *)0x115000+656*(i))
#define SLOT68 STATE67[0]
#define SIZE68 STATE67[1]
#define FIRST68 STATE67[2]
#define RESULT68 STATE67[3]
#define STAMP68 STATE67[4]

static int space68(byte c){return c==32 || c==9 || c==10;}
static unsigned arity68(byte op)
{
    switch (op) {
    case '?': return 3;
    case '+':case '-':case '*':case '<':case '=':case ';':case 's':return 2;
    case 'e':case 'f':case 'g':case 'i':case 'r':return 1;
    default:return 0;
    }
}

/* Independently walk prefix source and consume postfix bytes in lockstep.
 * Only unfinished parent operators are stacked. No VM or compiler calls. */
static int agrees68(const byte *s,unsigned n,const byte *record)
{
    byte ops[64],left[64];
    unsigned p=0,j=0,d=0,m=word(record);
    const byte *out=record+2;
    if (!m || m>640 || !blank(out+m,654-m)) return 0;
#define MATCH(v) do { if (j==m || out[j++]!=(v)) return 0; } while (0)
    for (;;) {
        while (p<n && space68(s[p])) ++p;
        if (p==n) return 0;
        byte c=s[p++];
        if (c=='(') {
            if (p==n || d==64) return 0;
            ops[d]=s[p++];
            left[d]=(byte)arity68(ops[d]);
            if (!left[d++]) return 0;
            continue;
        }
        if (c=='x') { MATCH('x'); }
        else {
            unsigned v=0;
            for (;;) {
                if (c<'0' || c>'9') return 0;
                v=10*v+c-'0';
                if (v>255) return 0;
                if (p==n || s[p]<'0' || s[p]>'9') break;
                c=s[p++];
            }
            MATCH('#'); MATCH(v);
        }
        if (p<n && !space68(s[p]) && s[p]!=')') return 0;
        for (;;) {
            while (p<n && space68(s[p])) ++p;
            if (!d) return p==n && j==m;
            byte op=ops[d-1],remaining=--left[d-1];
            if (op=='?') MATCH(remaining==2?'?':remaining?':':'!');
            if (remaining) break;
            if (p==n || s[p++]!=')') return 0;
            if (op!='?') MATCH(op);
            --d;
        }
    }
#undef MATCH
}

static int intact68(void)
{
    return same(BUILD(0),BUILD(1),656) && same(BUILD(1),BUILD(2),656)
        && word((const byte *)0xc002)==1012 && agrees68(SOURCE,1012,BUILD(0));
}
static void erase68(void)
{
    zero(BUILD(3),1360);
    zero((byte *)0x116000,5*4096);
#ifdef HISTORY71
    /* The eight control words end exactly where the job record begins. */
    zero((volatile byte *)BUTTON,32);
#elif defined(TRIAL69) || defined(POLICY70)
    zero((volatile byte *)BUTTON,36);
#else
    zero((volatile byte *)BUTTON,24);
#endif
}
static void heading68(const char *s)
{
    for (unsigned i=0;i<2000;++i) VGA[i]=0x0720;
#ifdef SHIFT76
    text(0,2,11,"AXIOM   /   OFFLINE SHIFT                                  SEED 76");
    text(23,2,7,"Synthetic only. A receipt is not proof of real delivery.");
    text(2,2,14,s);
#elif defined(ARCHIVE75)
    text(0,2,11,"AXIOM   /   OFFLINE INCIDENT RECOVERY                       SEED 75");
    text(23,2,7,"Disposable volumes only. No operations or notifications.");
    text(2,2,14,s);
#elif defined(CYCLE74)
    text(0,2,11,"AXIOM   /   INCIDENT CYCLES                                SEED 74");
    text(23,2,7,"Synthetic events. No sending. Cycle 9 never wraps to cycle 0.");
    text(2,2,14,s);
#elif defined(UNIQUE73)
    text(0,2,11,"AXIOM   /   INCIDENT ADMISSION                              SEED 73");
    text(23,2,7,"Synthetic events. Counts accepted runs only. No sending.");
    text(2,2,14,s);
#elif defined(FRESH72)
    text(0,2,11,"AXIOM   /   TWO INCIDENT RECORDS                             SEED 72");
    text(23,2,7,"Synthetic events. Two local journals. No sending.");
    text(2,2,14,s);
#elif defined(HISTORY71)
    text(0,2,11,"AXIOM   /   INCIDENT HISTORY                                 SEED 71");
    text(23,2,7,"Synthetic events. Local journal only. No sending.");
    text(2,2,14,s);
#elif defined(POLICY70)
    text(0,2,11,"AXIOM   /   INCIDENT RULE                                    SEED 70");
    text(23,2,7,"Synthetic jobs. Local proposals only. No sending or disk writes.");
    text(2,2,14,s);
#elif defined(TRIAL69)
    text(0,2,11,"AXIOM   /   COMPILER TRIAL                                    SEED 69");
    text(23,2,7,"Compiler sandbox only. No program execution, installation or writes.");
    text(2,2,14,s);
#else
    text(0,2,11,"AXIOM   /   READ-ONLY BUILD DESK                              SEED 68");
    text(2,2,14,s);
    text(23,2,7,"No execution. No installation. No disk writes.");
#endif
}
static int stop68(const char *s)
{
    erase68();
    heading68("STOPPED   /   Reboot for a new review.");
    text(5,2,12,s);
    return 0;
}
static int snapshot68(void)
{
    unsigned t=SLOT68,n=SIZE68;
    return t && t<=COUNT && n && n<=CAP && check67(1)
        && identical67(t-1,n) && shape(S,n) && intact68();
}
#ifdef POLICY70
#include "policy70.h"
#elif !defined(TRIAL69)
static int show68(void)
{
    unsigned n=SIZE68;
    if (STAMP68!=0x6832 || !snapshot68() || word(PACKET+4)!=n ||
        !same(PACKET+10,S,n) || !same(BUILD(3),BUILD(4),656) ||
        !agrees68(S,n,BUILD(3))) return stop68("Output or source refused.");
    unsigned m=word(BUILD(3)),equal=same(BUILD(3),BUILD(0),656),slot=SLOT68;
    zero((byte *)0x116000,5*4096);
    heading68("BUILD CHECKED   /   Two copies match the saved source.");
    text(5,2,7,"Saved slot:       Source bytes:           Output bytes:");
    num(5,14,slot);num(5,37,n);num(5,61,m);
    text(8,2,11,equal?"Same bytecode as the boot compiler.":"Different bytecode. Boot compiler unchanged.");
    text(11,2,7,"First 16 output bytes, hexadecimal (or fewer):");
    const char *digits="0123456789ABCDEF";
    for (unsigned j=0;j<16 && j<m;++j) {
        byte c=BUILD(3)[2+j];
        VGA[13*80+2+j*3]=0x0f00+digits[c>>4];
        VGA[13*80+3+j*3]=0x0f00+digits[c&15];
    }
    text(18,2,14,"Translation only. This does not establish safe behavior.");
    text(20,2,7,"Esc or F10   Erase the output and stop");
    RESULT68=m;
    STAMP68=0;
    for (;;) {
        unsigned k=key(4);
        if (k==1 || k==STOP) return stop68("Output erased.");
    }
}
#else
#include "trial69.h"
#endif
static unsigned page68(unsigned p,unsigned n)
{
    unsigned y=5,x=0;
    FIRST68=p;
    text(3,2,7,"Slot:       Bytes:         First byte (zero based):");
    num(3,8,SLOT68);num(3,24,n);num(3,56,p);
    for (;p<n && y<5+VIEW;++p) {
        byte c=S[p];
        if (c==10) {
            VGA[y*80+2+x]=0x0824;
            ++y; x=0;
        } else VGA[y*80+2+x++]=0x0f00+(c==9?26:c);
    }
    text(19,2,7,"Dim $ = line break. Arrow = tab. Esc cancels. F10 stops.");
    return p;
}
#ifdef ARCHIVE75
#include "archive75.h"
#endif
__attribute__((section(".text.entry")))
int boot61(unsigned event,unsigned result)
{
#ifdef SHIFT76
    if (!event) zero(LABEL76,8);
#ifdef PEER76
    return event?stop68("Recipient unavailable."):mail76(0);
#endif
#endif
#ifdef ARCHIVE75
    /* This build never dispatches a compiler or an operational rule. */
    return event?stop68("Recovery unavailable."):archive75();
#endif
#ifdef POLICY70
    if (event>=7) return policy70(event,result);
    BUTTON[6]=0;
#elif defined(TRIAL69)
    if (event>=7) return trial69(event,result);
    MODE69=0;
#else
    (void)result;
    if (event==7) return show68();
#endif
    if (event) return stop68(event==1?"Compiler refused the document.":
                             event==5?"Compiler timeout.":"Safety stop.");
    SUBMISSIONS=0;
    const char *msg="Select a saved version. Nothing submitted.";
    for (;;) {
        erase68();
        heading68(msg);
        text(6,2,11,"F3   Latest complete     F4   Previous complete     F10   Stop");
        text(9,2,7,"Partial saves are never selected. The journal may be out of date.");
#ifdef POLICY70
        text(10,2,7,"F8   Use original incident policy without loading a rule");
#endif
        unsigned k=key(1);
#ifdef POLICY70
        if (k==0x42) return operate70(0,"Original selected.");
#endif
        if (k==STOP) return stop68("Session ended.");
        if (k!=0x3d && k!=0x3e) continue;
        Book b;
        if (!validate67(&b)) return stop68("Storage refused.");
        unsigned slot=k==0x3d?b.last:b.previous;
        if (!slot) {msg="No such complete version.";continue;}
        SLOT68=slot;
        unsigned n=length67(slot-1);
        SIZE68=n;
        extract67(slot-1,n,S);
        unsigned p=0;
        for (;;) {
            heading68("SOURCE   /   Review the selected version.");
            unsigned next=page68(p,n);
            text(21,2,11,next==n?"F6   Preview build":"PgDn   Read next page before building");
            k=key(2);
            if (k==STOP) return stop68("Session ended.");
            if (k==1) break;
            if (next<n && k==0x151) p=next;
            if (next<n || k!=0x40) continue;
            heading68("CONFIRM   /   Y builds this version in memory. Other keys cancel.");
            page68(p,n);
            if (in(0x64)&1) return stop68("Input already pending.");
            k=key(3);
            if (k==STOP) return stop68("Session ended.");
            if (k!=Y) break;
            if (!snapshot68()) return stop68("Source or compiler changed.");
            PACKET[4]=(byte)n; PACKET[5]=(byte)(n>>8);
            copy(PACKET+10,S,n);
            STAMP68=0x6832;
            ++SUBMISSIONS;
            return 1;
        }
        msg="Review cancelled.";
    }
}
