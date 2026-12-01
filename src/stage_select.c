/*
 * stage_select.c - the stage_select mod (stage_select.h; openspec change
 * stage-select-mod).
 *
 * The title's screen 2 is the developers' stage select: 40 stages, the
 * cursor on the d-pad, A or START to start one, B back to the main menu.
 * No retail path sets it. The mod opens it from the title's main
 * menu by writing title_substate, so the game's own select code runs from
 * there on (stage_select_logic.h has the rules).
 *
 * Threads: the menu's row and the host action only queue a request
 * (s_req); every guest write happens in on_frame or on_enable, which
 * xbox_mod_frame runs on the guest's thread between the pad poll and the
 * frame's work. The status row reads guest dwords from the menu's thread:
 * a stale value there only shows the wrong hint for a frame.
 *
 * The boss rushes (24..27) hang on NOW LOADING and 38 is not in the game,
 * so the cursor skips over them, as cat's debug_menu does (design D3).
 * on_frame runs before the select's handler and reads the same d-pad bytes
 * it will: for a step that would land on one of the five it puts the
 * cursor one step short of the next safe entry, so the game's own step
 * lands there and an A in the same frame starts that one. The game's
 * tables are left as they are.
 *
 * Switched off while the select shows, the mod puts the title back on its
 * main menu, so no unguarded select is left on screen.
 *
 * Off (the default, every golden): on_frame returns before reading the
 * guest, so nothing is written.
 */
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "stage_select.h"
#include "stage_select_logic.h"
#include "gen/recomp_names.h"

#if defined(RECOMP_ENV_HAVE_ENHANCE_KEYS) && defined(__has_include)
#  if __has_include("mod.h")
#    include "mod.h"
#    if XBOX_MOD_API_VERSION >= 7
#      define STAGE_SELECT_MOD 1
#    endif
#  endif
#endif

/* Every name the mod reads, or no mod in this release. */
#ifdef STAGE_SELECT_MOD
#if XBR_HAVE(game_mode)
#if XBR_HAVE(title_substate)
#if XBR_HAVE(pad_index)
#if XBR_HAVE(stage_cursor)
#if XBR_HAVE(stage_enable)
#if XBR_HAVE(stage_labels)
#if XBR_HAVE(pad_states)
#if XBR_HAVE(pad_dpad_edge)
#if XBR_HAVE(pad_dpad_repeat)
#define STAGE_SELECT_NAMES 1
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#endif

/* Past the four pad states: not the array (zero before the pad init). */
#define GUEST_RAM 0x04000000u

#ifdef STAGE_SELECT_NAMES

#include "enhance_menu.h"

/* A row's help, where the toolkit has the field (overlay-revamp D5). */
#ifdef ENHANCE_MENU_HELP
#  define ROW_HELP(h) , h
#else
#  define ROW_HELP(h)
#endif

enum { SET_ENABLE, SET_N };
enum { CTL_OPEN, CTL_N };

static const char *const k_offon[] = { "off", "on", NULL };

static const struct xbox_mod_setting k_set[SET_N] = {
    /* name, key, env, aliases, label, help, unit, kind, live, flags,
     * def, lo, hi, step, choices */
    [SET_ENABLE] = { "enable", NULL, "RECOMP_STAGE_SELECT", NULL, "Stage select",
      "If you cannot select an entry (gets skipped over), it's because the"
      " entry has been tested to be broken/unusable.",
      NULL, XBOX_SET_ENUM, ENHANCE_LIVE, XBOX_SET_ENABLE, 0, 0, 0, 0, k_offon },
};

static const struct xbox_mod_control k_ctl[CTL_N] = {
    /* id, label, help, when, kind, defaults, aliases, env */
    [CTL_OPEN] = { "open", "Open the stage select",
      "Opens the stage select at the title's main menu, as the row on this page.",
      "at the main menu", XBOX_CTL_ACTION, NULL, NULL, "RECOMP_STAGE_SELECT_KEY" },
};

static const struct xbox_mod_desc k_desc = {
    XBOX_MOD_DESC_VERSION, sizeof k_desc, "Stage select",
    "The game's unused stage select: any of its 40 stages from the title."
    " The d-pad picks, A or START starts, B goes back. The card at the top"
    " left names the stage under the cursor. If you cannot select an entry"
    " (gets skipped over), it's because the entry has been tested to be"
    " broken/unusable.",
    NULL, "1", k_set, SET_N, k_ctl, CTL_N
};

static const struct xbox_mod s_mod;
static const struct xbox_mod_api *s_api;

/* Guest thread only, but s_req (any thread sets, the guest thread takes). */
static int s_on;
static int s_req;
static int s_open_action = -1;
static int s_dir = 1;                       /* the cursor's last way, for a skip */
static uint32_t s_sub = UINT32_MAX;         /* title_substate in the select last frame */
static char s_shown[SSEL_TEXT];             /* the card's last text */

static uint32_t rd(uint32_t va)
{
    return XBOX_MOD_MEM32(s_api, va);
}

static uint32_t enable_va(int i)
{
    return XBR_VA(stage_enable) + 4u * (uint32_t)i;
}

static void label(int idx, char *out, size_t cap)
{
    ssel_label((const uint8_t *)(s_api->mem + XBR_VA(stage_labels)
                                 + (uint32_t)idx * SSEL_LABEL_BYTES),
               SSEL_LABEL_BYTES, out, cap);
}

/* The d-pad step the select's handler adds this frame, from the bytes it
 * reads (pad_states[pad_index]); 0 with no pad. */
static int pad_step(void)
{
    uint32_t base = rd(XBR_VA(pad_states)), pad = rd(XBR_VA(pad_index));
    const uint8_t *p;

    if (!base || pad >= SSEL_PADS || base > GUEST_RAM - SSEL_PADS * XBR_VAL(pad_state_size))
        return 0;
    p = (const uint8_t *)(s_api->mem + base + pad * XBR_VAL(pad_state_size));
    return ssel_step(p[XBR_VAL(pad_dpad_edge)], p[XBR_VAL(pad_dpad_repeat)]);
}

/* Keep the cursor off the skipped entries; returns where it is after the
 * game's step this frame. */
static int guard_cursor(void)
{
    int now = (int)rd(XBR_VA(stage_cursor)), step = pad_step(), to;

    if (now < 0 || now >= SSEL_STAGES)
        return (int)((uint32_t)now % SSEL_STAGES);   /* not the select's: left alone */
    if (step)
        s_dir = step < 0 ? -1 : 1;
    to = ssel_cursor_guard(now, s_dir, step, SSEL_UNSAFE);
    if (to != now) {
        XBOX_MOD_MEM32(s_api, XBR_VA(stage_cursor)) = (uint32_t)to;
        s_api->log(&s_mod, "cursor %d%+d: skipped to %d", now, step,
                   (to + step + SSEL_STAGES) % SSEL_STAGES);
    }
    return (to + step + SSEL_STAGES) % SSEL_STAGES;
}

static void show(const char *text)
{
    if (strcmp(text, s_shown) != 0 && s_api->status(&s_mod, text[0] ? text : NULL) == 0)
        snprintf(s_shown, sizeof s_shown, "%s", text);
}

/* The cursor goes first and the screen last, so the game's first select
 * frame already reads a cursor that starts a stage. */
static void open_now(void)
{
    uint32_t en[SSEL_STAGES];
    int i;

    for (i = 0; i < SSEL_STAGES; i++)
        en[i] = rd(enable_va(i));
    XBOX_MOD_MEM32(s_api, XBR_VA(stage_cursor)) = ssel_open_cursor(rd(XBR_VA(stage_cursor)), en);
    s_dir = 1;
    XBOX_MOD_MEM32(s_api, XBR_VA(title_substate)) = SSEL_SUB_SELECT;
    s_api->log(&s_mod, "stage select opened");
    s_api->toast(&s_mod, "Stage select open: close this menu to use it");
}

static void on_frame(void *user)
{
    uint32_t mode, sub, prev;
    int req;

    (void)user;
    req = __atomic_exchange_n(&s_req, 0, __ATOMIC_ACQ_REL);
    if (s_open_action >= 0 && s_api->action_pressed(s_open_action))
        req = 1;
    if (!s_on || !s_api->mem) {
        if (req)
            s_api->toast(&s_mod, "Stage select: turn the mod on first");
        return;
    }
    mode = rd(XBR_VA(game_mode));
    sub = rd(XBR_VA(title_substate));
    if (req) {
        if (ssel_can_open(mode, sub, rd(XBR_VA(pad_index)))) {
            open_now();
            sub = SSEL_SUB_SELECT;
        } else if (mode == SSEL_MODE_TITLE && sub == SSEL_SUB_PRESS) {
            s_api->toast(&s_mod, "Stage select: press START, then open it at the main menu");
        } else {
            s_api->toast(&s_mod, "Stage select: only at the title's main menu");
        }
    }
    prev = s_sub;
    s_sub = ssel_in_select(mode, sub) ? sub : UINT32_MAX;
    if (s_sub == UINT32_MAX) {
        /* Out of the select: A or START picked the stage under the cursor
         * when the title moved on to its fade (screen 0xA). */
        if (prev != UINT32_MAX && mode == SSEL_MODE_TITLE && sub == 0xAu) {
            uint32_t cur = rd(XBR_VA(stage_cursor));
            char name[SSEL_LABEL_BYTES / 2];

            if (cur < SSEL_STAGES) {
                label((int)cur, name, sizeof name);
                s_api->log(&s_mod, "picked %u %s", cur, name);
            }
        }
        show("");
        return;
    }
    {
        int i = guard_cursor();
        char name[SSEL_LABEL_BYTES / 2], text[SSEL_TEXT];

        label(i, name, sizeof name);
        ssel_card(i, name, text, sizeof text);
        show(text);
    }
}

static void on_enable(int on, void *user)
{
    (void)user;
    if (on == s_on)
        return;
    s_on = on;
    s_sub = UINT32_MAX;
    s_shown[0] = 0;   /* off: the toolkit drops the card itself */
    /* Off with the select up would leave it unguarded (right from 23, then
     * A, starts a boss rush and hangs), so it goes back to the main menu.
     * on_enable runs on the guest thread, like on_frame. */
    if (!on && s_api->mem
        && ssel_in_select(rd(XBR_VA(game_mode)), rd(XBR_VA(title_substate)))) {
        XBOX_MOD_MEM32(s_api, XBR_VA(title_substate)) = SSEL_SUB_MENU;
        s_api->log(&s_mod, "off with the select up: back to the main menu");
    }
    s_api->log(&s_mod, "%s", on ? "on" : "off");
}

/* ---- the rows on the mod's page (menu thread) ---------------------------- */

static void open_set(const struct enhance_item *it, const char *value)
{
    (void)it, (void)value;
    __atomic_store_n(&s_req, 1, __ATOMIC_RELEASE);
}

static const char *status_get(const struct enhance_item *it, char *buf, size_t n)
{
    uint32_t mode, sub;

    (void)it;
    if (s_api->setting(&k_desc, SET_ENABLE) == 0)
        return snprintf(buf, n, "turn the mod on first"), buf;
    if (!s_api->mem)
        return snprintf(buf, n, "the game has not started"), buf;
    mode = rd(XBR_VA(game_mode));
    sub = rd(XBR_VA(title_substate));
    if (ssel_can_open(mode, sub, rd(XBR_VA(pad_index))))
        snprintf(buf, n, "ready (main menu)");
    else if (ssel_in_select(mode, sub))
        snprintf(buf, n, "open: close this menu to use it");
    else if (mode == SSEL_MODE_TITLE && sub == SSEL_SUB_PRESS)
        snprintf(buf, n, "press START, then open it at the main menu");
    else
        snprintf(buf, n, "go to the title's main menu first");
    return buf;
}

static const struct enhance_item k_open_row = {
    "mods.stage_select.open_now", "Open the stage select", NULL, ENHANCE_ITEM_ACTION,
    NULL, 0, 0, 0, "at the main menu", open_set, NULL, ENHANCE_LIVE, ENHANCE_ITEM_NOSAVE,
    NULL, NULL ROW_HELP("Opens the game's unused stage select at the title's main menu")
};

static const struct enhance_item k_status_row = {
    "mods.stage_select.status", "Status", NULL, ENHANCE_ITEM_INFO,
    NULL, 0, 0, 0, NULL, NULL, status_get, ENHANCE_LIVE, ENHANCE_ITEM_NOSAVE,
    NULL, NULL ROW_HELP("Whether the stage select can open now, and why not")
};

static int init(const struct xbox_mod_api *api)
{
    if (api->size < offsetof(struct xbox_mod_api, status) + sizeof api->status)
        return 1;   /* no v7 status card */
    s_api = api;
    /* Inited dormant (switched off, the menu able to turn it on) or on. */
    s_on = api->setting(&k_desc, SET_ENABLE) != 0;
    s_open_action = api->control_action(&k_desc, CTL_OPEN);
#if XBOX_MOD_API_VERSION >= 10
    /* A pad recording can open it with a !stage_select.open step. */
    if (api->size >= offsetof(struct xbox_mod_api, action_pad_fireable)
                         + sizeof api->action_pad_fireable
        && s_open_action >= 0)
        api->action_pad_fireable(s_open_action);
#endif
    /* The open action fires through the actions hook, which the menu arms
     * when it is on; with RECOMP_MENU=0 the mod's switch arms it. */
    api->actions_arm("mods.stage_select.enable");
    api->on_frame(on_frame, NULL);
    api->on_enable(on_enable, NULL);
    api->menu_add(&k_open_row);
    api->menu_add(&k_status_row);
    if (s_on)
        api->log(&s_mod, "on");
    return 0;
}

static const struct xbox_mod s_mod = { "stage_select", init, NULL, &k_desc, XBOX_MOD_NEED_POKE };

const void *stage_select_mod(void)
{
    return &s_mod;
}

#else /* no mod API v7, or a name this release lacks: stock */

const void *stage_select_mod(void)
{
    return NULL;
}

#endif
