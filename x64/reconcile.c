/* QEMU legacy IDE only. Fixed IDENTIFY and READ SECTORS commands.
 * No data-out, flush, disk-write or network interface. */
#include <stdint.h>
typedef uint8_t byte;
uint32_t reconcile(const byte *, const byte *, const byte *, const byte *);
#define SNAP(i) ((byte *)(uintptr_t)(0x110000+0x11000*(i)))
#define VGA ((volatile uint16_t *)0xb8000)
#define REPORT ((volatile uint32_t *)0x100100)

static byte in(uint16_t port)
{
    byte v;
    __asm__ volatile ("inb %1,%0":"=a"(v):"d"(port));
    return v;
}
static void out(uint16_t port,byte v)
{
    __asm__ volatile ("outb %0,%1"::"a"(v),"d"(port));
}
static int ready(unsigned p,unsigned data)
{
    for(unsigned i=0;i<4000000;++i) {
        unsigned s=in(p+7);
        if (!s || s==255) return 0;
        if (s&128) continue;
        if (s&33) return 0;
        if ((s&8)==data) return 1;
    }
    return 0;
}
static int read_sector(unsigned unit,unsigned sector,int identify,byte *dst)
{
    unsigned p=unit<2 ? 0x1f0 : 0x170;
    out(p+6,(unit&1) ? 0xf0 : 0xe0);
    for(unsigned i=0;i<4;++i) (void)in(p+0x206);
    if (!ready(p,0)) return 0;
    out(p+2,1); out(p+3,sector); out(p+4,0); out(p+5,0);
    out(p+7,identify ? 0xec : 0x20);
    if (!ready(p,8)) return 0;
    unsigned count=256;
    __asm__ volatile ("cld; rep insw":"+D"(dst),"+c"(count):"d"((uint16_t)p):"memory");
    return ready(p,0);
}
static int load(unsigned u,const char *serial)
{
    byte *dst=SNAP(u);
    if (!read_sector(u,0,1,dst)) return 0;
    if (dst[120]!=0 || dst[121]!=8 || dst[122] || dst[123]) return 0;
    for (unsigned j=0;j<20;++j) if(dst[20+(j^1)]!=serial[j]) return 0;
    for(unsigned lba=0;lba<129;++lba)
        if (!read_sector(u,lba,0,dst+512*lba)) return 0;
    return 1;
}
static void text(unsigned line,unsigned x,unsigned color,const char *s)
{
    for (unsigned i=0;s[i] && i+x<80;++i) VGA[80*line+x+i]=s[i]+256*color;
}
static void number(unsigned line,unsigned n)
{
    char s[3]={(char)(n<10?' ':'0'+n/10),(char)('0'+n%10),0};
    text(line,39,15,s);
}
__attribute__((section(".text.entry")))
void boot61(void)
{
    for(unsigned i=0;i<2000;++i) VGA[i]=0x0720;
#ifdef BATCH62
    text(1,3,11,"AXIOM  /  RECEIPT RECONCILIATION                            SEED 62");
#else
    text(1,3,11,"AXIOM  /  RECEIPT RECONCILIATION                            SEED 61");
#endif
    text(3,3,7,"Offline simulation. Four virtual drives. Read-only inspection.");
    unsigned r=9;
#ifdef BATCH62
    if (load(0,"AXIOM62-WORK-0000001") && load(1,"AXIOM62-TEST-0000001") &&
        load(2,"AXIOM62-PEER-0000001") && load(3,"AXIOM62-KEEP-0000001")) {
#else
    if (load(0,"AXIOM60-WORK-0000001") && load(1,"AXIOM60-TEST-0000001") &&
        load(2,"AXIOM51-PEER-0000001") && load(3,"AXIOM51-KEEP-0000001")) {
#endif
        volatile uint64_t *pt=(volatile uint64_t *)0x4000;
        for (unsigned i=0x110;i<0x154;++i) pt[i]&=~(uint64_t)2;
        __asm__ volatile ("mov %%cr3,%%rax; mov %%rax,%%cr3":::"rax","memory");
        r=reconcile(SNAP(0),SNAP(1),SNAP(2),SNAP(3));
    }
    unsigned code=r&15;
    const char *s;
    switch (code) {
        case 1: s="UNSUPPORTED  /  Sender receipt lacks a committed acceptance."; break;
        case 2: s="CHECK RECIPIENT  /  Its two records are not settled."; break;
        case 3: s="GAP  /  More than one acceptance lacks a sender receipt."; break;
        case 4: s="INTERRUPTED  /  Sender receipt was not committed."; break;
        case 5: s="MISSING REPLY  /  One acceptance has no sender receipt."; break;
        case 6: s="PARTIAL  /  Equal histories, but notices remain."; break;
        case 7: s="MATCH  /  Every proposed notice has both records."; break;
        case 8: s="QUIET  /  No notice proposed or recorded."; break;
        case 9: s="DRIVE ERROR  /  Check the four virtual devices."; break;
        default: s="INVALID  /  Incomplete batch or malformed history."; break;
    }
    text(6,3,code==7 || code==8 ? 10 : 14,s);
    if (code && code<9) {
        text(9,3,7,"Expected notices");
        text(10,3,7,"Sender receipts");
        text(11,3,7,"Recipient local copies");
        text(12,3,7,"Recipient acceptances");
        for(unsigned i=0;i<4;++i) {
            number(9+i,(r>>(8+i*5))&31);
            if (i && (r & (8U<<i))) text(9+i,44,14,"+ uncommitted payload");
        }
    }
    text(16,3,7,"Counts include only committed records. No retries or repairs.");
    text(18,3,7,"Matching records do not establish origin, freshness or human receipt.");
    REPORT[0]=r;
    text(22,3,11,"Inspection ended. Preserve all four disks.");
    REPORT[1]=0x61544c48;
}
