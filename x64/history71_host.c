/* Run the exact guest scanner, substituting memory for IDE reads.
 * No inline device access is implemented or invoked by this test. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../workflows/triage/policy.c"
typedef uint8_t byte;
static byte IO[512],NEXT[512],records[48][512];
static unsigned used;
static unsigned word(const byte *b) { return b[0]+256u*b[1]; }
static int same(const byte *a,const byte *b,unsigned n) { return !memcmp(a,b,n); }
static int blank(const byte *a,unsigned n) {
    while (n--) if (*a++) return 0;
    return 1;
}
#define zero(b,n) memset(b,0,n)
#define copy(d,s,n) memcpy(d,s,n)
static int read_sector(unsigned unit,unsigned lba,int identify,byte *dst)
{
    if (unit!=1 || lba>48) abort();
    zero(dst,512);
    const char *id="AXIOM71-EVNT-0000001 DISPOSABLE QEMU ONLY 71";
    if (identify) {
        for (unsigned i=0;i<20;++i) dst[20+(i^1)]=id[i];
        for (unsigned i=0;i<40;++i) dst[54+(i^1)]=i<13?"QEMU HARDDISK"[i]:' ';
        dst[121]=8;
    } else if (!lba) copy(dst,id,44);
    else if (lba<=used) copy(dst,records[lba-1],512);
    return 1;
}
static void out(uint16_t port,byte v) { (void)port; (void)v; abort(); }
static byte in(uint16_t port) { (void)port; abort(); }
static int ready(unsigned port,unsigned data) { (void)port; (void)data; abort(); }
#include "history71.h"
static int valid(void)
{
    Log71 h={0};
    return scan71(&h,1) && h.sectors==used;
}
int main(void)
{
    if (fread(records,1,sizeof(records),stdin)!=sizeof(records) || getchar()!=EOF) return 1;
    unsigned cuts=0,missing=0;
    if (!valid()) return 2;
    for (used=1;used<=48;++used) {
        if (!valid()) return 3;
        byte *p=records[used-1],saved[512];
        copy(saved,p,512);
        for (unsigned n=1;n<512;++n) {
            zero(p+n,512-n);
            if (valid()) return 4;
            ++cuts;
            copy(p,saved,512);
        }
        for (unsigned n=0;n<512;++n) if (p[n]) {
            p[n]=0;
            if (valid()) return 5;
            ++missing;
            p[n]=saved[n];
        }
    }
    printf("49 prefixes accepted; %u short writes and %u nonzero bytes dropped individually refused\n",cuts,missing);
    return 0;
}
