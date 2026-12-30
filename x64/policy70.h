/* Only the supervisor knows job identities, sequence numbers or authority.
 * Fresh task inputs are exactly one of 32 equivalence classes. */
#include "../workflows/triage/policy.c"
#define TABLE70 (S+1536)
#define TRACE70 (S+1568)
#define GATE70 BUTTON[6]
#define CUR70 BUTTON[7]
#define STATE70 ((volatile unsigned *)0x100260)
#define TESTING70 0x7032u

static unsigned expected70(unsigned i)
{
    struct state job={5,(int32_t)((i>>2)&3)};
    int action=triage_step(&job,i>=16?5:6,i&3);
    return 8*job.level+action;
}

static int intact70(void)
{
    return STAMP68==0x6832 && snapshot68() &&
        word(PACKET+4)==SIZE68 && same(PACKET+10,S,SIZE68) &&
        same(BUILD(3),BUILD(4),656) && agrees68(S,SIZE68,BUILD(3));
}
static int complete70(void)
{
    if (CUR70!=32 || !intact70()) return 0;
    for (unsigned i=0;i<32;++i)
        if (TABLE70[i]!=expected70(i) || TRACE70[i]!=3) return 0;
    return 1;
}
static const char *level70(unsigned v)
{
    return v==VERIFIED?"CLEAR":v==FAILED?"FAILED":v==CRITICAL?"CRITICAL":"UNKNOWN";
}
static const char *action70(unsigned v)
{
    switch (v) {
    case QUIET:return "QUIET";
    case REPLAY:return "REPLAY";
    case HOLD:return "HOLD";
    case OPEN:return "OPEN";
    case ESCALATE:return "ESCALATE";
    case RECOVER:return "RECOVER";
    default:return "UPDATE";
    }
}

#ifdef CYCLE74
#include "cycle74.h"
#endif
#ifdef FRESH72
#include "fresh72.h"
#define Log71 Log72
#define Entry71 Entry72
#define LIMIT71 LIMIT72
#define STEPS71 STEPS72
#define save71 save72
#elif defined(HISTORY71)
#define STEPS71 2u
#include "history71.h"
#endif
#if defined(SHIFT76) && !defined(ARCHIVE75)
#include "mail76.h"
#endif
static int operate70(unsigned active,const char *msg)
{
    /* A manual rollback retains these supervisor-owned job states. */
    struct state jobs[2]={{-1,UNKNOWN},{-1,UNKNOWN}};
    unsigned count=0,notices=0,last=7,index=32,who=2,seq=10;
#ifdef CYCLE74
    unsigned cycle=10;
#endif
    if (!active) erase68();
#ifdef HISTORY71
    Log71 history={0};
#ifdef FRESH72
    if (!scan72(&history,1)) return stop68("History pair refused. Check both drives.");
#else
    if (!scan71(&history,1)) return stop68("Incident history refused.");
#endif
    for (;count<history.sectors/STEPS71;++count) {
        Entry71 e=history.items[count];
        struct state *j=jobs+e.job;
        index=4*j->level+e.signal+(j->seq>=e.seq?16:0);
        last=triage_step(j,e.seq,e.signal);
        notices+=last>=OPEN;
    }
    if (count) msg="Restored history. No new proposal.";
#if defined(SHIFT76) && !defined(ARCHIVE75)
    if (!bind76(&history)) return stop68("Mailbox refused. Preserve all drives.");
#endif
#endif
    for (;;) {
        GATE70=active;
        heading68(active?"CHECKED RULE   /   32 of 32 transitions":"ORIGINAL POLICY   /   Local only");
        text(4,2,14,msg);
        for (unsigned j=0;j<2;++j) {
            unsigned row=7+2*j;
#ifdef CYCLE74
            job74(row,j,jobs[j].seq);
#else
            text(row,2,7,j?"Job B   Sequence:":"Job A   Sequence:");
            if (jobs[j].seq<0) text(row,21,7,"-");
            else num(row,21,(unsigned)jobs[j].seq);
#endif
            text(row,29,11,level70(jobs[j].level));
            STATE70[2*j]=jobs[j].seq+1;
            STATE70[2*j+1]=jobs[j].level;
        }
        text(12,2,7,"Decision:               Events:         Proposals:");
        if (last<7) text(12,12,14,action70(last));
        num(12,38,count);num(12,57,notices);
#ifdef HISTORY71
        if (history.sectors%STEPS71) {
            text(15,2,14,"Incomplete event. F7 reviews the pending input. No other entry.");
        } else if (count==LIMIT71) {
#ifdef CYCLE74
            text(15,2,14,"History full. Retry checks only. No further saves.");
#else
            text(15,2,14,"History full. No further entries.");
#endif
        } else
#endif
#ifdef CYCLE74
        text(15,2,7,"Key in: job A/B, cycle digit, run digit, signal. Esc clears.");
#else
        text(15,2,7,"Key in: job A/B, sequence 0-9, then signal. Esc clears.");
#endif
        text(16,2,7,"V verified   F failed   C critical   D done but unverified");
        text(18,2,11,"Entry:");
        if (who<2) text(18,10,11,who?"B":"A");
#ifdef CYCLE74
        if (who==2) cycle=10;
        if (cycle<10) { num(18,12,cycle);text(18,13,7,"/"); }
        if (seq<10) num(18,14,seq);
#else
        if (seq<10) num(18,12,seq);
#endif
        text(20,2,7,active?"F4   Roll back, keep job state      F10   Stop":"F10   Stop");
#if defined(SHIFT76) && !defined(ARCHIVE75)
        text(21,2,11,"F2   Review local outbox. No automatic sends.");
#endif
        STATE70[4]=count; STATE70[5]=notices;
        STATE70[6]=last; STATE70[7]=index;
#ifdef CYCLE74
        unsigned k=key(who==2?6:cycle==10?7:seq==10?12:8);
#else
        unsigned k=key(who==2?6:seq==10?7:8);
#endif
        if (k==STOP) {
            zero((volatile byte *)STATE70,32);
            return stop68("Session ended.");
        }
        if (k==0x3e && active) {
            msg="Rolled back. Entry discarded.";
            goto rollback;
        }
#ifdef HISTORY71
        unsigned signal;
#if defined(SHIFT76) && !defined(ARCHIVE75)
        if (k==0x3c && who==2 && !(history.sectors%STEPS71)) {
            int state=mail76(&history);
            if (!state) return 0;
            if (state==2) {msg="Rolled back. Review cancelled.";goto rollback;}
            msg="Local only. No operation armed.";
            continue;
        }
#endif
#ifndef CYCLE74
        if (count==LIMIT71) continue;
#endif
        if (history.sectors%STEPS71) {
            if (k!=0x41) continue;
            Entry71 e=history.items[count];
#ifdef CYCLE74
            k=review74(e.job,e.seq,e.signal,jobs+e.job,history.sectors%STEPS71);
            if (k==0x3e && active) {msg="Rolled back. Event pending."; goto rollback;}
#else
            heading68("PENDING   /   Y confirms this event. Esc returns. F10 stops.");
            text(6,2,11,e.job?"Job B   Sequence:":"Job A   Sequence:");
            num(6,21,e.seq);
#ifdef FRESH72
            text(10,2,11,"Verified writes out of 4:");
            num(10,30,history.sectors%STEPS71);
#endif
            text(8,2,7,e.signal==VERIFIED?"VERIFIED":e.signal==FINISHED?"FINISHED (unverified)":level70(e.signal));
            if (in(0x64)&1) return stop68("Busy keyboard.");
            k=key(11);
#endif
            if (k==STOP) {
                zero((volatile byte *)STATE70,32);
                return stop68("Session ended.");
            }
            if (k!=Y) continue;
            who=e.job;seq=e.seq;signal=e.signal;
        } else {
#endif
        if (k==1) {who=2;seq=10;continue;}
        if (who==2 && (k==30 || k==48)) {who=k==48;continue;}
#ifdef CYCLE74
        if (who!=2 && cycle==10 && k>=2 && k<=11) {cycle=(k-1)%10;continue;}
#endif
        if (who!=2 && seq==10 && k>=2 && k<=11) {seq=(k-1)%10;continue;}
#ifndef HISTORY71
        unsigned
#endif
        signal=k==47?VERIFIED:k==33?FAILED:k==46?CRITICAL:k==32?FINISHED:4;
        if (seq>9 || who>1 || signal>3) {
            msg="Invalid entry. No event.";
            who=2;seq=10;continue;
        }
#ifdef CYCLE74
        seq+=10*cycle;
        struct state *prior=jobs+who;
        if (seq>prior->seq) {
            if (count==LIMIT71 || !forward74(prior->seq,seq)) {
                msg=count==LIMIT71?"History full. Not saved.":"Cycle refused. Start at cycle 0. Advance only from 9 to 0.";
                who=2;seq=10;continue;
            }
            if (seq && seq%10==0) {
                k=review74(who,seq,signal,prior,0);
                if (k==STOP) {
                    zero((volatile byte *)STATE70,32);
                    return stop68("Session ended.");
                }
                if (k==0x3e && active) {msg="Rolled back. Entry discarded."; goto rollback;}
                if (k!=Y) {msg="Cycle cancelled. No event.";who=2;seq=10;continue;}
            }
        }
#endif
#ifdef HISTORY71
        }
#endif
        if (count>=99999) return stop68("Session full.");
#if defined(SHIFT76) && !defined(ARCHIVE75)
        if (!bind76(&history)) return stop68("Mailbox refused. Preserve all drives.");
#endif
#ifdef TEST_70_USE
        if (active && count==1) TABLE70[31]^=1;
#endif
        if (active && !complete70()) {
            msg="Binding lost. No event. Retype on original.";
            goto rollback;
        }
        struct state *j=jobs+who;
#ifdef UNIQUE73
        if (seq<=j->seq) {
            /* Revalidate both histories even though no append will occur.
             * A stale unseen ID is not a recorded conflict. */
            if (!scan72(&history,0)) return stop68("History pair refused. Check both drives.");
            unsigned i;
            for (i=0;i<count;++i) {
                Entry72 e=history.items[i];
                if (e.job==who && e.seq==seq && e.signal!=signal) break;
            }
            if (i<count) {
                msg="Conflict. Existing run unchanged. No write or notice.";
                who=2; seq=10;
                continue;
            }
        }
#endif
        index=4*j->level+signal+(j->seq>=seq?16:0);
        if (active) {
            unsigned value=TABLE70[index];
            last=value&7;
            j->level=value>>3;
            if (seq>j->seq) j->seq=seq;
        } else last=triage_step(j,seq,signal);
#ifdef HISTORY71
#ifdef UNIQUE73
        if (last==REPLAY) {
            msg="Replay. No write or notice.";
            who=2; seq=10;
            continue;
        }
#endif
        Entry71 event={who,seq,signal,8*j->level+last};
        if (!save71(&history,count,event)) return stop68("Save unresolved. Reboot and check history.");
#endif
        ++count;
        if (last>=OPEN) ++notices;
        msg=last>=OPEN?"Local notice proposed. Not sent.":"No new proposal.";
        who=2;seq=10;
        continue;
rollback:
        active=0;who=2;seq=10;
        erase68();
    }
}

static int policy70(unsigned event,unsigned result)
{
    if (event==7) {
        if (GATE70 || !intact70()) return stop68("Invalid review.");
        heading68("BUILT   /   F9 reviews the 32-case test. No adoption.");
        if ((in(0x64)&1) || key(4)!=0x43) return stop68("Test cancelled.");
        heading68("TEST   /   Y runs 32 isolated cases. Other keys cancel.");
        if ((in(0x64)&1) || key(5)!=Y) return stop68("Test cancelled.");
        if (!intact70()) return stop68("Source changed.");
        GATE70=TESTING70;
        CUR70=0;
        zero(TABLE70,64);
    } else {
        unsigned i=CUR70;
        if (GATE70!=TESTING70 || i>=32 || PACKET[6]!=i || !blank(PACKET+7,3))
            return stop68("Bad evaluation state.");
        if (event!=8 || result!=expected70(i)) {
            unsigned failed=i;
            erase68();
            STATE70[8]=failed+1;
            return operate70(0,"Rule refused. No events processed.");
        }
        TABLE70[i]=(byte)result;
        TRACE70[i]=*((volatile byte *)0x100e51);
        CUR70=i+1;
    }
    if (CUR70<32) {
        PACKET[6]=(byte)CUR70;
        if (!++SUBMISSIONS) return stop68("Limit reached.");
        return 2;
    }
    GATE70=0;
    if (!complete70()) return stop68("Incomplete check.");
    heading68("MATCHED   /   32 of 32. Not selected.");
    text(6,2,7,"F5   Review selection       F4   Use original");
    unsigned k=key(9);
    if (k==0x3e) return operate70(0,"Selection declined.");
    if (k!=0x3f) return stop68("Selection cancelled.");
    heading68("SELECT   /   Y uses the checked table for this session only.");
    if ((in(0x64)&1) || key(10)!=Y) return stop68("Selection cancelled.");
#ifdef TEST_70_ADOPT
    TABLE70[31]^=1;
#endif
#ifdef TEST_70_COPY
    BUILD(3)[3]^=1;
    BUILD(4)[3]^=1;
#endif
    if (!complete70()) return stop68("Selection refused.");
    return operate70(1,"Selected. No events processed.");
}
