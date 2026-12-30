/* Seed 66. One set-1 keyboard, VGA and a dedicated disposable master.
 * No ABI exposes this console, its storage or its memory to user mode. */
#include <stdint.h>
typedef uint8_t byte;
#include "ata_read.h"

#define VGA ((volatile uint16_t *)0xb8000)
#define BUTTON ((volatile unsigned *)0x100240)
#define SUBMISSIONS (*(volatile unsigned *)0x100234)
#define PACKET ((byte *)0x116400)
#define S ((byte *)0x117000)
#define SLOT(i) (S+512*(i))
#define IO SLOT(4)
#define NEXT SLOT(5)
#define CHECK SLOT(6)
#define LINE SLOT(7)
#define LIMIT 72u
#define COUNT 4u
#define STOP 0x44u
#define Y 0x15u

static void zero(volatile byte *p,unsigned n)
{
    while (n--) *p++=0;
}
static void copy(byte *p,const byte *s,unsigned n)
{
    while (n--) *p++=*s++;
}
static int same(const byte *a,const byte *b,unsigned n)
{
    while (n--) if (*a++!=*b++) return 0;
    return 1;
}
static int blank(const byte *a,unsigned n)
{
    while (n--) if (*a++) return 0;
    return 1;
}
static int media(void)
{
#ifdef EDIT67
    const char *id="AXIOM67-FILE-0000001";
#else
    const char *id="AXIOM66-TEXT-0000001";
#endif
    if (!read_sector(0,0,1,IO) || IO[120] || IO[121]!=8 || IO[122] || IO[123]) return 0;
    for (unsigned i=0;i<20;++i)
        if (IO[20+(i^1)]!=id[i]) return 0;
    for (unsigned i=0;i<40;++i)
        if (IO[54+(i^1)]!=(i<13?"QEMU HARDDISK"[i]:' ')) return 0;
    if (!read_sector(0,0,0,IO)) return 0;
    for (unsigned i=0;i<512;++i)
#ifdef EDIT67
        if (IO[i]!=(i<20?id[i]:i<44?" DISPOSABLE QEMU ONLY 67"[i-20]:0)) return 0;
#else
        if (IO[i]!=(i<20?id[i]:i<44?" DISPOSABLE QEMU ONLY 66"[i-20]:0)) return 0;
#endif
    return 1;
}

#ifndef EDIT67
static int valid(const byte *p,unsigned slot)
{
    if (!same(p,(const byte *)"AX66TEXT",8) || p[8]!=slot+1 ||
        !p[9] || p[9]>LIMIT || !blank(p+10+p[9],502-p[9])) return 0;
    for (unsigned i=0;i<p[9];++i) {
        byte c=p[10+i];
        if (c!=9 && (c<32 || c>126)) return 0;
    }
    if (slot && same(SLOT(slot-1)+9,p+9,503)) return 0;
    return 1;
}

/* Return length of occupied prefix in sectors. Odd = one pending line.
 * With compare set, enforce equality of every cached payload as well.
 * Payloads uniquely determine the expected complement sectors. */
static int scan(int compare)
{
    if (!media()) return -1;
    unsigned n=0;
    for (unsigned i=0;i<2*COUNT;++i) {
        if (!read_sector(0,1+i,0,IO)) return -1;
        if (blank(IO,512)) continue;
        if (n!=i) return -1;
        byte *p=SLOT(i/2);
        if (i&1) {
            for (unsigned j=0;j<512;++j)
                if ((p[j]^IO[j])!=255) return -1;
        } else {
            if (!valid(IO,i/2)) return -1;
            if (compare) {
                if (!same(p,IO,512)) return -1;
            } else copy(p,IO,512);
        }
        ++n;
    }
    return (int)n;
}

#endif
#ifndef COMPILE68
static int put(unsigned used,const byte *src)
{
    unsigned lba=used+1;
#ifdef EDIT67
    if (used>=6*COUNT || !media() || !read_sector(0,lba,0,IO) || !blank(IO,512))
#else
    if (used>=2*COUNT || !media() || !read_sector(0,lba,0,IO) || !blank(IO,512))
#endif
        return 0;
    unsigned p=0x1f0;
    out(p+6,0xe0);
    for (unsigned i=0;i<4;++i) (void)in(p+0x206);
    if (!ready(p,0)) return 0;
    out(p+2,1); out(p+3,lba); out(p+4,0); out(p+5,0); out(p+7,0x30);
    if (!ready(p,8)) return 0;
    unsigned n=256;
    __asm__ volatile ("cld; rep outsw":"+S"(src),"+c"(n):"d"((uint16_t)p):"memory");
    if (!ready(p,0)) return 0;
    out(p+7,0xe7);
    if (!ready(p,0) || !read_sector(0,lba,0,IO)) return 0;
#ifdef TEST67_VERIFY
    if (used%6+1==TEST67_VERIFY) IO[23]^=1;
#endif
#ifdef TEST67_CUT
    if (used%6+1==TEST67_CUT) return 0;
#endif
#ifdef TEST66_VERIFY
    if (used%2+1==TEST66_VERIFY) IO[23]^=1;
#endif
#ifdef TEST66_CUT
    if (used%2+1==TEST66_CUT) return 0;
#endif
    return same(IO,CHECK,512);
}
#endif
#ifndef EDIT67
static int save(unsigned n)
{
    if (n>=2*COUNT || scan(1)!=(int)n || !valid(NEXT,n/2)) return 0;
    byte *p=SLOT(n/2);
    if (!(n&1)) {
        copy(p,NEXT,512);
        copy(CHECK,p,512);
        if (!put(n,p)) return 0;
        ++n;
        if (scan(1)!=(int)n) return 0;
    }
    if (!same(p,NEXT,512)) return 0;
    for (unsigned i=0;i<512;++i) CHECK[i]=p[i]^255;
    return put(n,CHECK) && scan(1)==(int)n+1;
}

#endif
static void text(unsigned y,unsigned x,unsigned col,const char *s)
{
    while (*s && x<80) VGA[y*80+x++]=(byte)(*s++)+col*256;
}
static void num(unsigned y,unsigned x,unsigned v)
{
    do {
        VGA[y*80+x--]=0xf30+v%10;
        v/=10;
    } while (v);
}
#ifndef EDIT67
static void draw(const char *msg,unsigned n,unsigned rev,unsigned result,int value)
{
    for (unsigned i=0;i<2000;++i) VGA[i]=0x0720;
    text(1,3,11,"AXIOM   /   LISP NOTEBOOK                                      SEED 66");
    text(3,3,7,"Source only    /    Local test drive    /    No automatic execution");
    text(5,3,14,msg);
    if (value) num(5,32,result);
    if (rev) {
        text(7,3,11,"Version:");
        num(7,13,rev);
    }
    text(9,3,7,"Argument and expression    /    72 characters maximum");
    for (unsigned i=0;i<n;++i) VGA[803+i]=0x1f00+(LINE[i]==9?26:LINE[i]);
    VGA[803+n]=0x1f5f;
    text(13,3,7,"F2  Save text     F3  Latest     F4  Previous     F6  Pending");
    text(14,3,7,"F5  Review run    Backspace  Edit    Esc  Clear    F10 Stop");
    text(17,3,11,"Submitted:");
    num(17,23,SUBMISSIONS);
    text(19,3,7,"Load into an empty line. An arrow within the line denotes a tab.");
    text(21,3,7,"Example:   40 (+ x 2)");
}

#endif
/* Only a completed press/release produces an event. Repeats or chords
 * cannot confirm a preview. Shift is a modifier, not an action. */
#ifdef EDIT67
#define KEY_MASK (~128u)
#else
#define KEY_MASK 127
#endif
static unsigned key(unsigned state)
{
    unsigned held=0,shift=0,bad=0;
#ifdef EDIT67
    unsigned extended=0;
#endif
    BUTTON[0]=state;
    for (;;) {
        unsigned s=in(0x64);
        if (!(s&1)) { __asm__ volatile("pause"); continue; }
        unsigned b=in(0x60);
        if ((s&0xe0) || b==0xe1) { BUTTON[0]=0; return STOP; }
#ifdef EDIT67
        if (b==0xe0) {
            if (extended) bad=1;
            extended=256;
            continue;
        }
        if (extended) {
            b+=extended;
            extended=0;
        }
#else
        if (b==0xe0) { bad=1; continue; }
#endif
        if (b==STOP) { BUTTON[0]=0; return b; }
        if ((b&KEY_MASK)==42 || (b&KEY_MASK)==54) {
            if (b&128) {
                if (held) bad=1;
                shift=0;
            } else {
                if (held || shift) bad=1;
                shift=128;
            }
            continue;
        }
        if (!(b&128)) {
            if (held || !b) bad=1;
            held=b;
        } else if (held) {
            BUTTON[0]=0;
            return !bad && (b&KEY_MASK)==held ? held+shift : 0;
        }
    }
}
#if !defined(COMPILE68) || defined(TRIAL69)
static byte character(unsigned k)
{
    static const char lower[]="..1234567890-=.\tqwertyuiop....asdfghjkl;....zxcvbnm...... ";
    static const char upper[]="..!@#$%^&*()_+.\tQWERTYUIOP....ASDFGHJKL:....ZXCVBNM<>?... ";
    _Static_assert(sizeof(lower)==59 && sizeof(upper)==59,"key map");
    if ((k&127)>=58) return 0;
    byte c=(k&128?upper:lower)[k&127];
    return c=='.'?0:c;
}
#endif
#ifdef EDIT67
#include "edit67.h"
#else
static int parse(unsigned n)
{
    uint64_t x=0;
    unsigned i=0;
    while (i<n && LINE[i]>='0' && LINE[i]<='9') {
        x=x*10+LINE[i++]-'0';
        if (x>UINT32_MAX) return 0;
    }
    if (!i || i>=n || LINE[i++]!=' ') return 0;
    while (n>i && (LINE[n-1]==' ' || LINE[n-1]==9)) --n;
    if (i>=n) return 0;
    PACKET[4]=(byte)(n-i);
    for (unsigned j=0;j<4;++j) PACKET[6+j]=(byte)(x>>(8*j));
    copy(PACKET+10,LINE+i,n-i);
    return 1;
}
static int halt(const char *reason)
{
    zero(S,4096);
    zero(PACKET,128);
    for (unsigned i=0;i<2000;++i) VGA[i]=0x0720;
    text(1,3,11,"AXIOM   /   LISP NOTEBOOK                                      SEED 66");
    text(5,3,12,"STOPPED   /   Restart and inspect.");
    text(7,3,14,reason);
    BUTTON[0]=0;
    return 0;
}

__attribute__((section(".text.entry")))
int boot61(unsigned event,unsigned result)
{
    if (!event) SUBMISSIONS=0;
    if (event>=5) return halt(event==5?"Compiler timeout.":"Safety stop.");
    const char *msg=event==1?"Compiler refused the program.":
        event==2?"Runtime refused the program.":event==3?"Execution timeout.":
        event==4?"Value:":"Ready. No program submitted.";
    unsigned n=0,rev=0,invalid=0;
    int value=event==4;
    for (;;) {
        zero(S,3584);
        draw(msg,n,rev,result,value);
        value=0;
        unsigned k=key(1);
        if (k==STOP) return halt("Session ended.");
        if (k==1) {
            zero(LINE,512);
            n=rev=invalid=0;
            msg="Cleared.";
            continue;
        }
        if (invalid) continue;
        if (k==0x3c || k==0x3f) {  /* F2 or F5 */
            if (!n) { msg="Nothing to submit."; continue; }
            if (k==0x3f) {
                draw("RUN   /   Y compiles and runs this line. Other keys cancel.",n,rev,0,0);
                k=key(3);
                if (k==STOP) return halt("Session ended.");
                if (k!=Y) { msg="Run cancelled."; continue; }
                if (!parse(n)) { msg="Invalid argument or expression."; continue; }
                if (++SUBMISSIONS==0) return halt("Submission limit.");
                zero(S,4096);
                return 1;
            }
            int used=scan(0);
            if (used<0) { msg="Storage refused. No save."; continue; }
            unsigned slot=(unsigned)used/2;
            if (slot && SLOT(slot-1)[9]==n && same(SLOT(slot-1)+10,LINE,n)) {
                msg="Already saved. No write."; continue;
            }
            if (slot==COUNT) { msg="Notebook full. No write."; continue; }
            copy(NEXT,(const byte *)"AX66TEXT",8);
            NEXT[8]=(byte)(slot+1);
            NEXT[9]=(byte)n;
            copy(NEXT+10,LINE,n);
            if ((used&1) && !same(NEXT,SLOT(slot),512)) {
                msg="Different draft pending. No write."; continue;
            }
            draw(used&1?"RESUME   /   Y finishes this save. Other keys cancel.":
                     "SAVE   /   Y saves text only. Other keys cancel.",n,slot+1,0,0);
            k=key(2);
            if (k==STOP) return halt("Session ended.");
            if (k!=Y) { msg="Save cancelled."; continue; }
            if (!save((unsigned)used)) return halt("Save unconfirmed.");
            rev=slot+1;
            msg="Saved text. Not submitted.";
            continue;
        }
        if (k==0x3d || k==0x3e || k==0x40) {
            if (n) { msg="Clear the line before loading."; continue; }
            int used=scan(0);
            if (used<0) { msg="Storage refused. No load."; continue; }
            int v=k==0x40?(used&1?used/2+1:0):used/2-(k==0x3e);
            if (v<=0) { msg="No such draft."; continue; }
            rev=(unsigned)v;
            n=SLOT(rev-1)[9];
            copy(LINE,SLOT(rev-1)+10,n);
            msg=k==0x40?"Pending text. Not submitted.":"Loaded text. Not submitted.";
            continue;
        }
        rev=0;
        if (k==14) {
            if (n) LINE[--n]=0;
        } else {
            byte c=character(k);
            if (!c || n>=LIMIT) {
                invalid=1; msg="Input refused. Esc clears the line."; continue;
            }
            LINE[n++]=c;
        }
        msg="Editing. Nothing submitted.";
    }
}
#endif
