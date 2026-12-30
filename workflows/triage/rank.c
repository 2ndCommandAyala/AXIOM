/* Fixed-point inference only. No incident actions, I/O, storage or runtime.
 * Hidden values have scale 16; the output has scale 256. All products sum
 * to less than 4*5*127*127 + 16*127 in magnitude on the checked domain. */
#include <stdint.h>
#include "rank_params.h"

static inline int relu(int x) { return x > 0 ? x : 0; }

__attribute__((section(".text.entry")))
uint64_t rank_batch(const uint8_t *data, unsigned n, uint8_t *grades)
{
    if (!n || n > 400)
        return 0;
    for (unsigned i = 0; i < n; ++i) {
        int s = data[3*i], q = data[3*i+1], e = data[3*i+2];
        if (s > 1 || q+e > 3)
            return 0;
        int z = 16*P20
              + P16*relu(P0*s + P1*q + P2*e + P3)
              + P17*relu(P4*s + P5*q + P6*e + P7)
              + P18*relu(P8*s + P9*q + P10*e + P11)
              + P19*relu(P12*s + P13*q + P14*e + P15);
        grades[i] = '0' + (z>=-512) + (z>=-256) + (z>=0) + (z>=256) + (z>=512);
    }
    return n;
}
