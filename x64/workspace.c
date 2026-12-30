/* Read-only Seed 63; EDIT64 adds a lab-only completion journal.
 * No active sessions, serial, NIC or outgoing messages. */
#include <stdint.h>
typedef uint8_t byte;
#include "ata_read.h"
int project63(const byte *,unsigned,uint32_t *);
#define VGA ((volatile uint16_t *)0xb8000)
#define RAW ((byte *)0x115000)
#define GRANT ((uint32_t *)0x114000)
#define STATE ((volatile uint32_t *)0x100800)

static void clear(volatile byte *p, unsigned n)
{
    while (n--) *p++=0;
}
static void line(unsigned y,unsigned x,unsigned c,const char *t)
{
    for (unsigned i=0;t[i] && i+x<80;++i)
        VGA[y*80+x+i]=(uint16_t)(byte)t[i]+256*c;
}
static void number(unsigned y,unsigned x,unsigned v)
{
    do {
        VGA[80*y+x--]=0x0f30+v%10;
        v/=10;
    } while (v);
}
static void heading(const char *title)
{
    STATE[0]=0;
    for (unsigned i=0;i<2000;++i) VGA[i]=0x0720;
#ifdef PAIR65
    line(1,3,11,"AXIOM   /   PAIRED WORKSPACES                                 SEED 65");
    line(3,3,7,"Fictional records. A matching pair can still be out of date.");
#elif defined(EDIT64)
    line(1,3,11,"AXIOM   /   LOCAL WORKSPACES                                  SEED 64");
    line(3,3,7,"Fictional data only. Completion is a record, not an execution.");
#else
    line(1,3,11,"AXIOM   /   LOCAL WORKSPACES                                  SEED 63");
    line(3,3,7,"Fictional data only. Read-only. This keyboard is not a login.");
#endif
    line(5,3,14,title);
    line(22,3,11,"1 Atlas    2 Birch    Esc lock    F10 stop");
}
static void which(unsigned d)
{
    line(7,3,11,d==1?"ATLAS":"BIRCH");
}
static void locked(void)
{
    heading("LOCKED   /   Select a workspace.");
    line(9,3,7,"Viewing text and proposing a task require separate confirmations.");
    line(11,3,7,"No task is executed. No permission is restored from a disk.");
}
#ifndef EDIT64
static int load(unsigned d)
{
    const char *serial=d==1?"AXIOM63-VIEW-0000001":"AXIOM63-VIEW-0000002";
    unsigned u=d-1;
    if (!read_sector(u,0,1,RAW)) return -1;
    for (unsigned i=0;i<20;++i)
        if (RAW[20+(i^1)]!=serial[i]) return -1;
    if (RAW[120]!=0 || RAW[121]!=8 || RAW[122] || RAW[123]) return -1;
    if (!read_sector(u,0,0,RAW)) return -1;
    for (unsigned i=0;i<512;++i)
        if (RAW[i]!=(i<20?(byte)serial[i]:0)) return -1;
    if (!read_sector(u,1,0,RAW) || !read_sector(u,2,0,RAW+512)) return -1;
    return project63(RAW,d,GRANT);
}
#endif
static void view(unsigned d)
{
    heading("VIEW ONLY   /   Permission consumed. Esc clears this screen.");
    which(d);
    line(7,25,7,"Revision");
    number(7,39,RAW[10]+256u*RAW[11]);
    line(9,3,15,(const char *)RAW+16);
    line(12,3,11," ID    STATUS     DUE    TASK");
    for (unsigned i=0;i<4;++i) {
        byte *r=RAW+80+48*i;
        unsigned y=14+i;
        number(y,5,r[0]);
        line(y,10,r[1]==1?14:7,r[1]==1?"OPEN":"DONE");
        number(y,23,r[2]+256u*r[3]);
        line(y,28,7,(const char *)r+5);
    }
}
static unsigned key(void)
{
    /* Exactly one make/break pair. Extra keys or repeats invalidate it.
     * Never interpret keystrokes stored in a note or a task title. */
    unsigned held=0,bad=0;
    for (;;) {
        unsigned status=in(0x64);
        if (!(status&1)) { __asm__ volatile("pause"); continue; }
        unsigned b=in(0x60);
        if (status&0xe0 || b==0xe0 || b==0xe1) { bad=1; continue; }
        if (b==0x44) return b;
        if (!(b&128)) {
            if (held || !b) bad=1;
            held=b;
        } else return (!bad && held && (b&127)==held)?held:0;
    }
}
#ifdef EDIT64
#include "edit64.h"
#endif
__attribute__((section(".text.entry")))
int boot61(unsigned event, uint64_t returned)
{
    unsigned d=0,action=0;
    clear(RAW,4096);
    clear((byte *)GRANT,4096);
    if (event==0) {
        clear((byte *)STATE,64);
        locked();
    } else {
        unsigned id=STATE[2],which_desk=STATE[1];
        STATE[1]=STATE[2]=0;
        if (event!=1 || returned!=id || which_desk<1 || which_desk>2) {
            heading("STOPPED   /   Planner refused. No proposal released.");
            line(22,3,7,"Restart required. No action taken.                      ");
            return 0;
        }
        heading("PROPOSAL ONLY   /   Permission consumed. No action taken.");
        which(which_desk);
        if (id) {
            line(10,3,7,"Earliest open task ID:");
            number(10,29,id);
        } else line(10,3,7,"No open tasks.");
    }
    for (;;) {
        STATE[0]=1;
        unsigned b=key();
        STATE[0]=0;
        if (b==0x44) {
            heading("STOPPED   /   No action taken.");
            line(22,3,7,"Restart required.                                       ");
            return 0;
        }
        if (b==2 || b==3) {
            d=b-1;
            action=0;
            heading("SELECTED   /   Choose one purpose.");
            which(d);
            line(10,3,7,"N view note and tasks    P propose the earliest open task");
#ifdef EDIT64
            line(12,3,7,"E record a completion on the selected test drive");
        } else if (d && !action && b==0x12) {
            action=b;
            heading("CONFIRM   /   Y once, or Esc to lock.");
            which(d);
            line(10,3,7,"Show the task list to choose an edit. No write yet.");
#endif
        } else if (d && !action && (b==0x31 || b==0x19)) {
            action=b;
            heading("CONFIRM   /   Y once, or Esc to lock.");
            which(d);
            line(10,3,7,b==0x31?"View note and tasks on this screen.":"Give pending IDs and deadlines only to the planner.");
        } else if (d && action && b==0x15) {
#ifdef EDIT64
            History h;
            int id=scan64(d,&h);
#ifdef PAIR65
            if (id<0) {
                heading("REFUSED   /   Invalid or mismatched workspace pair.");
                which(d);
                line(10,3,7,"Check both drives before restoring. No record released.");
            }
#else
            if (id<0) heading("REFUSED   /   Invalid workspace or history.");
#endif
            else if (action==0x12) {
                int result=edit64(d,h);
                if (result<0) {
                    clear(RAW,4096);
                    clear((byte *)GRANT,4096);
                    heading(result==-1?"STOPPED   /   Edit cancelled.":
                        "STOPPED   /   Save unconfirmed. Restart and inspect.");
                    line(22,3,7,"Restart required.                                       ");
                    return 0;
                }
            } else if (action==0x31) {
                view(d);
                show_tail64(h);
            } else if (h.tail) {
                heading("REFUSED   /   Finish the interrupted edit before planning.");
            }
#else
            int id=load(d);
            if (id<0) heading("REFUSED   /   Invalid workspace. Nothing restored.");
            else if (action==0x31) view(d);
#endif
            else {
                STATE[1]=d;
                STATE[2]=(unsigned)id;
                ++STATE[3];
                clear(RAW,4096);
                heading("CHECKING   /   Local proposal only.");
                return 1;
            }
            clear(RAW,4096);
            clear((byte *)GRANT,4096);
            d=action=0;
        } else {
            d=action=0;
            locked();
        }
    }
}
