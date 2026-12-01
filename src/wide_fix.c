/*
 * wide_fix.c - the wide mod's maths (wide_fix.h; openspec change wide-mod).
 * wide_mod.c has the hooks and the reasons.
 */
#include <string.h>
#include "wide_fix.h"

#define REC_SIZE 0x34u
#define REC_MAX  4096u

float wide_cull_scale(unsigned aw, unsigned ah)
{
    /* enhance.c's own wide test: it already refuses 4:3 and narrower */
    if (!aw || !ah || aw * 3u <= ah * 4u)
        return 0.0f;
    return (float)(4.0 * ah / (3.0 * aw));
}

int wide_flare_nudge(uint8_t *mem, uint32_t p, uint32_t end)
{
    int n = 0;

    if (end < p || end - p > REC_SIZE * REC_MAX)
        return -1;
    for (; p < end; p += REC_SIZE) {
        uint32_t type, z;

        memcpy(&type, mem + p, 4);
        memcpy(&z, mem + p + 0x18u, 4);
        /* only a positive, finite, non-zero z: +0.0 gives w 0, never the
         * 2D layer, and a negative or non-finite one is not the flare's */
        if (type == 2u && z - 1u < 0x7F7FFFFFu) {
            z += 1u;
            memcpy(mem + p + 0x18u, &z, 4);
            n++;
        }
    }
    return n;
}
