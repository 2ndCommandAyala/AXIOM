/* Independent, bounded review: no policy header or proposer state.
 * Reconstruct the relevant history from earlier arrivals for every row.
 * At most 200*199/2 prior-row inspections. Only observations are inputs. */
#include <stdint.h>

__attribute__((section(".text.entry")))
uint64_t witness_batch(const uint8_t *rows, unsigned count, uint8_t *answers)
{
    if (!count || count > 200)
        return 0;
    for (unsigned i = 0; i < count; ++i) {
        const uint8_t *now = rows + i * 3;
        if (now[0] > 7 || now[1] < 1 || now[1] > 32 || now[2] > 3)
            return 0;
        unsigned last = 0, failures = 0;
        int seen = 0;
        for (const uint8_t *p = rows; p < now; p += 3) {
            if (p[0] != now[0])
                continue;
            if (p[1] == now[1]) {
                if (p[2] != now[2])
                    return 0;
                seen = 1;
                break;
            }
            /* Previous rows already passed contiguous-order checks.
             * A redelivery is not another outcome. Gaps are inconclusive. */
            if (p[1] <= last)
                continue;
            last = p[1];
            if (p[2] == 3)
                failures = 0;
            else if (p[2] != 0)
                ++failures;
        }
        if (seen)
            answers[i] = '1';             /* replay */
        else if (now[1] != last + 1)
            return 0;
        else if (!now[2])
            answers[i] = '2';             /* hold */
        else if (now[2] == 3)
            answers[i] = failures ? '5' : '0';
        else if (!failures)
            answers[i] = '3';             /* open */
        else
            answers[i] = failures == 2 ? '4' : '0';
    }
    return count;
}
