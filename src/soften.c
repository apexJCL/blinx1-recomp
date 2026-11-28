/*
 * soften.c - the tap maths behind fx.soften and fx.soften_intensity (see
 * soften.h).
 *
 * Why the layout check: the quad is .data the game could one day rewrite
 * (another resolution, a debug path). Only a pair that is still the stock
 * t1 = t0 - 1 is moved, so anything else is drawn as the game left it.
 *
 * Why fine divides by the scale at each call and not at configure time:
 * render.scale is the renderer's, and the offset must follow it whenever it
 * is read. At scale 1 fine and intensity 1 give exactly 1, which the
 * wrapper takes as "nothing to move": 1x is the stock frame, byte for byte.
 *
 * Why atomics: the soften mod (soften_mod.c) reconfigures from the mod
 * frame while the wrapper reads on the guest thread that draws; the
 * intensity is kept as its bits so each load is whole. The pair may tear
 * for one call, which draws one frame with the old value.
 */
#include <math.h>
#include <string.h>
#include "soften.h"

static int s_mode = SOFTEN_ON;
static uint64_t s_k_bits = 0x3FF0000000000000ull;   /* 1.0 */

static float f_of(uint32_t u)
{
    float f;

    memcpy(&f, &u, sizeof f);
    return f;
}

static uint32_t u_of(float f)
{
    uint32_t u;

    memcpy(&u, &f, sizeof u);
    return u;
}

int soften_tap(uint32_t t0u, uint32_t t1u, double d, uint32_t *out)
{
    float t0 = f_of(t0u), t1 = f_of(t1u);

    if (!isfinite(t0) || !isfinite(t1) || t1 != t0 - 1.0f)
        return 0;
    if (!(d > 0.0))   /* NaN too: a plain copy is never worse than stock */
        d = 0.0;
    else if (d > 1.0)
        d = 1.0;
    *out = u_of((float)((double)t0 - d));
    return 1;
}

static uint32_t ld(const uint8_t *p)
{
    uint32_t v;

    memcpy(&v, p, sizeof v);
    return v;
}

int soften_quad_move(uint8_t *q, uint32_t stride, uint32_t t0off, uint32_t t1off,
                     double d, uint32_t orig[4], uint32_t ours[4])
{
    int moved = 0;

    for (uint32_t i = 0; i < 4; i++) {
        uint8_t *v = q + i * stride;

        orig[i] = ld(v + t1off);
        ours[i] = orig[i];
        if (soften_tap(ld(v + t0off), orig[i], d, &ours[i]) && ours[i] != orig[i]) {
            memcpy(v + t1off, &ours[i], sizeof ours[i]);
            moved = 1;
        }
    }
    return moved;
}

void soften_quad_restore(uint8_t *q, uint32_t stride, uint32_t t1off,
                         const uint32_t orig[4], const uint32_t ours[4])
{
    for (uint32_t i = 0; i < 4; i++) {
        uint8_t *a = q + i * stride + t1off;

        if (ld(a) == ours[i])
            memcpy(a, &orig[i], sizeof orig[i]);
    }
}

void soften_configure(int mode, double k)
{
    uint64_t b;

    if (mode != SOFTEN_OFF && mode != SOFTEN_FINE)
        mode = SOFTEN_ON;
    memcpy(&b, &k, sizeof b);
    __atomic_store_n(&s_k_bits, b, __ATOMIC_RELAXED);
    __atomic_store_n(&s_mode, mode, __ATOMIC_RELAXED);
}

double soften_offset(unsigned scale)
{
    int mode = __atomic_load_n(&s_mode, __ATOMIC_RELAXED);
    uint64_t b = __atomic_load_n(&s_k_bits, __ATOMIC_RELAXED);
    double k;

    if (mode == SOFTEN_OFF)
        return 0.0;
    memcpy(&k, &b, sizeof k);
    if (mode == SOFTEN_FINE && scale > 1)
        k /= (double)scale;
    return k;
}
