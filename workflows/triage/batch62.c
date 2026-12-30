/* Bound recipient: the first 16 bytes are a notice, followed separately
 * by four little-endian terminal records. No access to the sender VM. */
#include <stdint.h>
typedef uint8_t byte;

static uint32_t word(const byte *a)
{
    return a[0] | (uint32_t)a[1]<<8 | (uint32_t)a[2]<<16 | (uint32_t)a[3]<<24;
}

__attribute__((section(".text.entry")))
int check62(const byte *item, const byte *batch)
{
    unsigned seen=0, found=0;
    for (unsigned i=0;i<4;++i) {
        const byte *job=batch+i*16;
        unsigned state=word(job), due=word(job+4);
        if ((state!=2 && state!=3) || due<12 || due>3155759996U) return 0;
        for (unsigned j=0;j<4;++j) {
            unsigned v=job[8+j];
            if (v>3) return 0;
            unsigned decision=0;
            if (state==3) {
                if (v==0) decision='2';
                else if (v==3) decision='0';
                else decision='3';
            }
            if (job[12+j]!=decision) return 0;
            if (decision!='3' || ++seen!=item[6]) continue;
            if (item[7]!=i+1 || item[8]!='0' || item[9]!='1'+i ||
                item[10]!=j+1 || item[11]!='3' || item[12]!=v ||
                item[13]!=j+1) return 0;
            found=1;
        }
    }
    return found;
}
