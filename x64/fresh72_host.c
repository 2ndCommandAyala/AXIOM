/* Exercise the guest's admission routine without access to any hardware.
 * Inputs: two Python reference histories of 48 sectors, no marker sectors. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../workflows/triage/policy.c"
typedef uint8_t byte;
static byte IO[512],NEXT[512],records[2][48][512];
static unsigned used[2];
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
    if (unit<1 || unit>2 || lba>48) abort();
    const char *id=unit==1?"AXIOM72-BASE-0000001 DISPOSABLE QEMU ONLY 72":
                           "AXIOM72-KEEP-0000001 DISPOSABLE QEMU ONLY 72";
    zero(dst,512);
    if (identify) {
        for (unsigned i=0;i<20;++i) dst[20+(i^1)]=id[i];
        for (unsigned i=0;i<40;++i) dst[54+(i^1)]=i<13?"QEMU HARDDISK"[i]:' ';
        dst[121]=8;
    } else if (!lba) copy(dst,id,44);
    else if (lba<=used[unit-1]) copy(dst,records[unit-1][lba-1],512);
    return 1;
}
static void out(uint16_t port,byte v) { (void)port; (void)v; abort(); }
static byte in(uint16_t port) { (void)port; abort(); }
static int ready(unsigned port,unsigned data) { (void)port; (void)data; abort(); }
#include "fresh72.h"
static int accepted(void)
{
    Log72 h={0};
    if (!scan72(&h,1)) return 0;
    if (h.sectors!=used[0]+used[1] || !scan72(&h,0)) abort();
    return 1;
}
int main(void)
{
    if (fread(records,1,sizeof(records),stdin)!=sizeof(records) || getchar()!=EOF) return 1;
    unsigned complete=0,partial=0,refused=0,cuts=0;
    for (unsigned a=0;a<=48;++a) for (unsigned b=0;b<=48;++b) {
        used[0]=a; used[1]=b;
        int ok=accepted();
        if (ok!=(a==b || a==b+1)) return 2;
        if (!ok) ++refused;
        else if (a==b && !(a&1)) ++complete;
        else ++partial;
    }
    for (unsigned i=0;i<96;++i) {
        used[i%2]=i/2+1;
        used[1-i%2]=(i+1)/2;
        if (!accepted()) return 3;
        byte *p=records[i%2][i/2],saved[512];
        copy(saved,p,512);
        for (unsigned n=1;n<512;++n) {
            zero(p+n,512-n);
            if (accepted()) return 4;
            ++cuts;
            copy(p,saved,512);
        }
    }
    printf("%u complete, %u resumable, %u refused; %u short writes rejected\n",
           complete,partial,refused,cuts);
    return 0;
}
