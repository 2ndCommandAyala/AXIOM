/* Four append-only documents. The full disk prefix is cached only
 * during review, never during editing. S[0..1487] is the draft. */
#define JOURNAL ((byte *)0x118000)
#define BLOCK(i) (JOURNAL+512*(i))
#define CAP 1488u
#define PART 496u
#define VIEW 13u
#define SOURCE ((const byte *)0xc404)
#define STATE67 (BUTTON+1)

typedef struct {unsigned used,last,previous,interrupted;} Book;
static unsigned word(const byte *p){return p[0]+256u*p[1];}
static unsigned length67(unsigned slot){return word(BLOCK(6*slot)+10);}
static int fits(unsigned c,unsigned *row,unsigned *column)
{
    if (c==10) { *column=0; return ++*row<48; }
    if (c!=9 && (c<32 || c>126)) return 0;
    return ++*column<=72;
}
static int shape(const byte *doc,unsigned n)
{
    unsigned y=0,x=0;
    if (n>CAP) return 0;
    for (unsigned i=0;i<n;++i)
        if (!fits(doc[i],&y,&x)) return 0;
    return 1;
}
static int check67(int review)
{
    if (!media()) return 0;
    for (unsigned i=0;i<6*COUNT;++i) {
        if (!read_sector(0,i+1,0,IO)) return 0;
        if (review) {
            if (!same(BLOCK(i),IO,512)) return 0;
        } else copy(BLOCK(i),IO,512);
    }
    return 1;
}
static int validate67(Book *book)
{
    *book=(Book){0};
    if (!check67(0)) return 0;
    for (unsigned t=0;t<COUNT;++t) {
        unsigned done=0,y=0,x=0,n=length67(t);
        for (unsigned part=0;part<6;++part) {
            const byte *p=BLOCK(6*t+part);
            if (blank(p,512)) continue;
            if (t!=book->used || part!=done || !n || n>CAP) return 0;
            if (part<3) {
                if (!same(p,(const byte *)"AX67FILE",8) || p[8]!=t+1 ||
                    p[9]!=part || word(p+10)!=n || !blank(p+12,4)) return 0;
                for (unsigned i=0;i<PART;++i) {
                    byte c=p[16+i];
                    if (part*PART+i<n ? !fits(c,&y,&x) : c!=0) return 0;
                }
            } else {
                const byte *original=BLOCK(6*t+part-3);
                for (unsigned j=0;j<512;++j) if ((p[j]^original[j])!=255) return 0;
            }
            ++done;
        }
        if (done) {
            ++book->used;
            if (done==6) {
                book->previous=book->last;
                book->last=t+1;
            } else ++book->interrupted;
        }
    }
    return 1;
}
static void extract67(unsigned slot,unsigned n,byte *dst)
{
    for (unsigned i=0;i<n;++i)
        dst[i]=BLOCK(6*slot+i/PART)[16+i%PART];
}
static int identical67(unsigned slot,unsigned n)
{
    if (n!=length67(slot)) return 0;
    for (unsigned i=0;i<n;++i)
        if (S[i]!=BLOCK(6*slot+i/PART)[16+i%PART]) return 0;
    return 1;
}
#ifdef COMPILE68
#include "compile68.h"
#else
static int commit67(unsigned t,unsigned n)
{
    if (t>=COUNT || !n || !shape(S,n)) return 0;
    for (unsigned part=0;part<6;++part) {
        unsigned index=t*6+part;
        byte *p=BLOCK(index);
        if (!blank(p,512) || !check67(1)) return 0;
        if (part<3) {
            copy(p,(const byte *)"AX67FILE",8);
            p[8]=t+1;
            p[9]=part;
            p[10]=(byte)n;
            p[11]=(byte)(n>>8);
            for (unsigned i=0;i<PART && part*PART+i<n;++i)
                p[16+i]=S[part*PART+i];
        } else {
            for (unsigned i=0;i<512;++i) p[i]=BLOCK(index-3)[i]^255;
        }
        copy(CHECK,p,512);
        if (!put(index,p)) return 0;
    }
    return check67(1);
}

static unsigned start67(unsigned pos)
{
    while (pos && S[pos-1]!=10) --pos;
    return pos;
}
static unsigned end67(unsigned pos,unsigned n)
{
    while (pos<n && S[pos]!=10) ++pos;
    return pos;
}
static unsigned move67(unsigned k,unsigned pos,unsigned n)
{
    unsigned start=start67(pos),end=end67(pos,n);
    unsigned x=pos-start;
    switch (k) {
    case 0x14b:return pos?pos-1:pos;             /* left */
    case 0x14d:return pos<n?pos+1:pos;           /* right */
    case 0x147:return start;
    case 0x14f:return end;
    case 0x149:return 0;                        /* PgUp: start of text */
    case 0x151:return n;                        /* PgDn: end of text */
    case 0x148:
        if (!start) return pos;
        end=start-1;
        start=start67(end);
        break;
    case 0x150:
        if (end==n) return pos;
        start=end+1;
        end=end67(start,n);
        break;
    default:return pos;
    }
    return start+x<end?start+x:end;
}
static void screen67(const char *msg,unsigned n,unsigned pos,unsigned slot,unsigned skipped)
{
    unsigned row=0,lines=1;
    for (unsigned i=0;i<n;++i) if (S[i]==10) { ++lines; row+=i<pos; }
    unsigned top=row/VIEW*VIEW;
    for (unsigned i=0;i<2000;++i) VGA[i]=0x0720;
    text(0,2,11,"AXIOM   /   LISP SOURCE EDITOR                                SEED 67");
    text(1,2,14,msg);
    text(3,2,7,"Bytes:       Rows:      Cursor:    :     Slot:     Interrupted:");
    num(3,12,n); num(3,22,lines);
    num(3,36,row+1); num(3,39,pos-start67(pos)+1);
    if (slot) num(3,49,slot); else text(3,49,7,"-");
    num(3,66,skipped);
    unsigned i=0;
    for (unsigned j=0;j<top;++j) i=end67(i,n)+1;
    for (unsigned j=0;j<VIEW && top+j<lines;++j) {
        unsigned y=5+j;
        num(y,3,top+j+1);
        unsigned off=y*80+6,end=end67(i,n);
        for (unsigned a=i;a<end;++a)
            VGA[off+a-i]=0x0700+(S[a]==9?26:S[a]);
        if (pos>=i && pos<=end)
            VGA[off+pos-i]=(pos==end?0x5f:VGA[off+pos-i]&255)|0x3000;
        i=end+1;
    }
    text(19,2,11,"F7  Boot source    F2  Save    F3  Latest    F4  Previous    F10  Stop");
    text(20,2,7,"Arrows  Move    Home/End  Line    PgUp/PgDn  Document    Esc  Clear");
    text(21,2,7,"Enter  New line    Backspace/Delete  Remove    F8  Acknowledge limit");
    text(23,2,14,"TEXT ONLY   /   No draft can run or replace the boot compiler.");
    STATE67[0]=n; STATE67[1]=pos; STATE67[2]=slot; STATE67[3]=skipped;
}
static int stop67(const char *reason)
{
    zero(S,16384);
    zero((volatile byte *)BUTTON,24);
    for (unsigned i=0;i<2000;++i) VGA[i]=0x0720;
    text(5,3,12,"STOPPED   /   Restart and inspect.");
    text(7,3,14,reason);
    return 0;
}

__attribute__((section(".text.entry")))
int boot61(unsigned event,unsigned result)
{
    (void)result;
    if (event) return stop67("Compiler bootstrap refused.");
    SUBMISSIONS=0;
    const char *msg="Ready. Blank document.";
    unsigned n=0,pos=0,slot=0,skipped=0,blocked=0;
    for (;;) {
        zero(S+CAP,16384-CAP);
        screen67(msg,n,pos,slot,skipped);
        unsigned k=key(1);
        if (k==STOP) return stop67("Session ended.");
        if (k==1) {
            n=pos=slot=blocked=skipped=0;
            zero(S,CAP);
            msg="Cleared.";
            continue;
        }
        if (blocked) {
            if (k==0x42) { blocked=0;msg="Limit acknowledged. Check the retained text."; }
            continue;
        }
        if (k==0x3c || k==0x3d || k==0x3e || k==0x41) {
            if (k!=0x3c && n) {msg="Clear the document before loading.";continue;}
            if (k==0x41) {
                unsigned len=word((const byte *)0xc002);
                if (!len || !shape(SOURCE,len)) return stop67("Boot source refused.");
                copy(S,SOURCE,len);
                n=len;
                msg="Boot source copied. Editable text only.";
                continue;
            }
            if (k==0x3c && !n) {msg="Empty document. No write.";continue;}
            Book book;
            if (!validate67(&book)) {msg="Storage refused. No change.";continue;}
            skipped=book.interrupted;
            if (k!=0x3c) {
                unsigned id=k==0x3d?book.last:book.previous;
                if (!id) {msg="No such saved document.";continue;}
                slot=id;
                n=length67(slot-1);
                extract67(slot-1,n,S);
                msg="Loaded text only. Compiler unchanged.";
                continue;
            }
            if (book.last && identical67(book.last-1,n)) {
                msg="Already saved. No write.";
                continue;
            }
            if (book.used>=COUNT) {msg="Journal full. No write.";continue;}
            screen67("SAVE   /   Y saves this text in a new slot. Other keys cancel.",
                     n,pos,book.used+1,skipped);
            k=key(2);
            if (k==STOP) return stop67("Session ended.");
            if (k!=Y) {msg="Save cancelled.";continue;}
            if (!commit67(book.used,n)) return stop67("Save unconfirmed.");
            slot=book.used+1;
            msg="Saved text only. Compiler unchanged.";
            continue;
        }
        if (k==0x3f) {msg="Run unavailable. Text only.";continue;}
        if (k==0x14b || k==0x14d || k==0x147 || k==0x14f ||
            k==0x148 || k==0x150 || k==0x149 || k==0x151) {
            pos=move67(k,pos,n);
            continue;
        }
        if (k==14 || k==0x153) {
            if ((k==14 && !pos) || (k!=14 && pos==n)) continue;
            unsigned a=k==14?pos-1:pos;
            if (S[a]==10 && end67(a+1,n)-1-start67(a)>72) goto limit;
            copy(S+a,S+a+1,n-a-1);
            S[--n]=0;
            pos=a;
        } else {
            byte c=k==28?10:(k>=256?0:character(k));
            if (!c || n==CAP) goto limit;
            for (unsigned j=n;j>pos;--j) S[j]=S[j-1];
            S[pos]=c;
            if (!shape(S,n+1)) {
                copy(S+pos,S+pos+1,n-pos);
                S[n]=0;
                goto limit;
            }
            ++pos;
            ++n;
        }
        slot=0;
        msg="Editing. Changes not saved.";
        continue;
limit:
        blocked=1;
        msg="Input refused. F8 to retain these bytes or Esc to clear.";
    }
}
#endif
