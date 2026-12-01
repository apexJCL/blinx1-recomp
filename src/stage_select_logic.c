/*
 * stage_select_logic.c - the rules of the stage_select mod
 * (stage_select_logic.h).
 */
#include <stdio.h>
#include "stage_select_logic.h"

int ssel_can_open(uint32_t mode, uint32_t sub, uint32_t pad)
{
    return mode == SSEL_MODE_TITLE && sub == SSEL_SUB_MENU && pad < SSEL_PADS;
}

int ssel_in_select(uint32_t mode, uint32_t sub)
{
    return mode == SSEL_MODE_TITLE && sub == SSEL_SUB_SELECT;
}

int ssel_blocked(int idx)
{
    return idx >= 0 && idx < SSEL_STAGES && (SSEL_UNSAFE >> idx & 1);
}

int ssel_step(uint8_t edge, uint8_t repeat)
{
    int step = 0;

    if ((edge & 1) || (repeat & 4))
        step -= SSEL_ROW;
    if ((edge & 2) || (repeat & 8))
        step += SSEL_ROW;
    if ((edge & 4) || (repeat & 2))
        step -= 1;
    if ((edge & 8) || (repeat & 1))
        step += 1;
    return step;
}

static int wrap(int i)
{
    return ((i % SSEL_STAGES) + SSEL_STAGES) % SSEL_STAGES;
}

int ssel_cursor_fix(int now, int dir, uint64_t unsafe)
{
    int i, r = now;

    if (now < 0 || now >= SSEL_STAGES || !(unsafe >> now & 1))
        return now;
    dir = dir < 0 ? -1 : 1;
    for (i = 1; i < SSEL_STAGES; i++) {
        r = wrap(r + dir);
        if (!(unsafe >> r & 1))
            return r;
    }
    return now;   /* every entry unsafe: leave it */
}

int ssel_cursor_pre(int cur, int step, uint64_t unsafe)
{
    if (step == 0 || cur < 0 || cur >= SSEL_STAGES)
        return cur;
    return wrap(ssel_cursor_fix(wrap(cur + step), step, unsafe) - step);
}

int ssel_cursor_guard(int now, int dir, int step, uint64_t unsafe)
{
    return ssel_cursor_pre(ssel_cursor_fix(now, dir, unsafe), step, unsafe);
}

uint32_t ssel_open_cursor(uint32_t cur, const uint32_t *enable)
{
    if (cur < SSEL_STAGES && !ssel_blocked((int)cur) && enable[cur] == 1)
        return cur;
    return 0;
}

void ssel_label(const uint8_t *utf16, size_t n, char *out, size_t cap)
{
    size_t i, o = 0;

    if (!cap)
        return;
    for (i = 0; i + 1 < n && o + 1 < cap; i += 2) {
        unsigned u = utf16[i] | (unsigned)utf16[i + 1] << 8;

        if (!u)
            break;
        out[o++] = u >= 0x20 && u < 0x7F ? (char)u : '?';
    }
    out[o] = 0;
}

int ssel_card(int idx, const char *label, char *out, size_t cap)
{
    return snprintf(out, cap, "Stage select\n%d %s", idx, label);
}
