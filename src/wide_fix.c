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

int wide_shutter_stretch(uint8_t *mem, uint32_t p, uint32_t end, float k)
{
    int n = 0;

    if (end < p || end - p > REC_SIZE * REC_MAX || !(k > 1.0f && k < 16.0f))
        return -1;
    for (; p < end; p += REC_SIZE) {
        uint32_t type, z;
        float x;

        memcpy(&type, mem + p, 4);
        if (type != 2u)
            continue;
        memcpy(&x, mem + p + 0x10u, 4);
        if (x - x != 0.0f)      /* inf or NaN: not a vertex of ours */
            continue;
        x *= k;
        memcpy(mem + p + 0x10u, &x, 4);
        /* One ulp leaves a whole w (the flare's case) but not a 1/n one:
         * nv2a_aspect_flat_w takes |w n - 1| <= 1e-6, about 8 ulps at 0.5.
         * 64 ulps (under 8e-6 of w) clear both; w steers no 2D position. */
        memcpy(&z, mem + p + 0x18u, 4);
        if (z - 1u < 0x7F7FFFFFu - WIDE_STRETCH_ULPS) {
            z += WIDE_STRETCH_ULPS;
            memcpy(mem + p + 0x18u, &z, 4);
        }
        n++;
    }
    return n;
}
