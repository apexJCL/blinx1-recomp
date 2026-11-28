/*
 * soften_mod.c - the soften mod, shown to players as "Soften filter"
 * (soften_mod.h; openspec change soften-mod).
 *
 * The game's full-frame soften, as the gfx_focus_composite wrapper in
 * recomp_manual.c applies it (soften.c has the maths): on is the game's,
 * fine the same one-pixel soften at the host resolution (the game's frame
 * at 1x), off a sharp copy. The wrapper moves the tap on each call, so
 * every setting is live: the mod only hands soften.c the mode and
 * intensity, at init and after each change.
 *
 * fine is the shipped default (packaging/config.default.toml), an
 * exception to stock defaults the user chose (2026-11-07): above
 * 1x the game's tap is a ghost n pixels away, and 1x is unchanged.
 *
 * The shape is BLiNX 2's glow mod: the switch means "apply the settings
 * below", so off, or never inited (mods."soften.enable" off with the menu
 * off), is the game's soften whatever fx.soften says (design D3).
 *
 * A release whose name map lacks the composite or its quad has no such mod.
 */
#include <stddef.h>
#include "soften_mod.h"
#include "soften.h"
#include "gen/recomp_names.h"
#include "nv2a_backend_common.h"

#if defined(RECOMP_ENV_HAVE_ENHANCE_KEYS) && defined(__has_include)
#  if __has_include("mod.h")
#    include "mod.h"
#    if XBOX_MOD_API_VERSION >= 4
#      define SOFTEN_MOD 1
#    endif
#  endif
#endif

/* The release's map has the composite and its quad (recomp_manual.c's
 * wrapper is built only then). */
#if XBR_HAVE(gfx_focus_composite)
#if XBR_HAVE(focus_base_quad)
#  define SOFTEN_NAMES 1
#endif
#endif

#if defined(SOFTEN_MOD) && defined(SOFTEN_NAMES)

#include "enhance_menu.h"

enum { SET_ENABLE, SET_SOFTEN, SET_INTENSITY, SET_N };

static const char *const k_offon[] = { "off", "on", NULL };
static const char *const k_modes[] = { "off", "on", "fine", NULL };   /* SOFTEN_* */

/* Each help fits the menu's 160-byte tooltip (enhance_menu.c). */
static const struct xbox_mod_setting k_set[SET_N] = {
    /* name, key, env, aliases, label, help, unit, kind, live, flags,
     * def, lo, hi, step, choices */
    [SET_ENABLE] = { "enable", NULL, NULL, NULL, "Soften filter settings",
      "Apply the two settings below. Off draws the game's own soften.",
      NULL, XBOX_SET_ENUM, ENHANCE_LIVE, XBOX_SET_ENABLE, 1, 0, 0, 0, k_offon },
    [SET_SOFTEN] = { "soften", "fx.soften", "RECOMP_SOFTEN", NULL, "Soften filter",
      "On: the game's blend with the left pixel, a ghost above 1x. Fine:"
      " the same blend at screen resolution, the game's at 1x. Off: sharp.",
      NULL, XBOX_SET_ENUM, ENHANCE_LIVE, 0, SOFTEN_FINE, 0, 0, 0, k_modes },
    [SET_INTENSITY] = { "intensity", "fx.soften_intensity", "RECOMP_SOFTEN_INTENSITY", NULL,
      "Soften strength",
      "The tap's offset: 1 is the game's, 0 none. With Fine, or at 1x, 0.5 is"
      " half the soften; with On above 1x it shortens the ghost.",
      "x", XBOX_SET_FLOAT, ENHANCE_LIVE, 0, 1, 0, 1, 0.05, NULL },
};

static const struct xbox_mod_desc k_desc = {
    XBOX_MOD_DESC_VERSION, sizeof k_desc, "Soften filter",
    "BLiNX 1 softens every frame: it blends each pixel with the one to its"
    " left. Above 1x that blend lands 2 or more pixels away and smears the"
    " picture. Fine keeps it one screen pixel wide; off or weaker here.",
    NULL, "1", k_set, SET_N, NULL, 0
};

static const struct xbox_mod s_mod;
static const struct xbox_mod_api *s_api;
static int s_on;    /* guest thread only: init, then the mod frame */
static unsigned s_scale;    /* the render scale apply() last saw; same thread */

/* soften.c's mode and intensity from the settings now, and the mods=
 * line's state: the mod is active only while it changes the frame at the
 * render scale now (fine at 1x does not). */
static void apply(void)
{
    int mode = SOFTEN_ON;
    double k = 1.0;

    if (s_on) {
        mode = (int)s_api->setting(&k_desc, SET_SOFTEN);
        k = s_api->setting(&k_desc, SET_INTENSITY);
    }
    soften_configure(mode, k);
    s_scale = nv2a_host_render_scale();
    s_api->active(&s_mod, soften_offset(s_scale) != 1.0);
}

/* The menu can change render.scale live, which changes whether fine moves
 * the tap: recheck the mods= state when it does. */
static void on_frame(void *user)
{
    (void)user;
    if (nv2a_host_render_scale() != s_scale)
        apply();
}

static const char *mode_name(double v)
{
    unsigned i = (unsigned)v;

    return i < 3 ? k_modes[i] : "on";
}

static void on_setting(uint32_t idx, double value, void *user)
{
    (void)user;
    apply();
    /* With the switch off the value is kept for later, not applied. */
    if (idx == SET_SOFTEN)
        s_api->log(&s_mod, "soften %s%s", mode_name(value),
                   s_on ? "" : " (dormant: the mod is off)");
    else if (idx == SET_INTENSITY)
        s_api->log(&s_mod, "intensity %g%s", value,
                   s_on ? "" : " (dormant: the mod is off)");
}

static void on_enable(int on, void *user)
{
    (void)user;
    if (on == s_on)
        return;
    s_on = on;
    apply();
    s_api->log(&s_mod, "%s", on ? "on" : "off (the game's soften)");
}

static int init(const struct xbox_mod_api *api)
{
    s_api = api;
    s_on = api->setting(&k_desc, SET_ENABLE) != 0;
    apply();
    if (s_on)
        api->log(&s_mod, "on: soften %s, intensity %g, offset %g texel at %ux",
                 mode_name(api->setting(&k_desc, SET_SOFTEN)),
                 api->setting(&k_desc, SET_INTENSITY),
                 soften_offset(nv2a_host_render_scale()), nv2a_host_render_scale());
    api->on_setting(&k_desc, on_setting, NULL);
    api->on_enable(on_enable, NULL);
    api->on_frame(on_frame, NULL);
    return 0;
}

/* needs: the wrapper writes the guest's quad for the call. */
static const struct xbox_mod s_mod = { "soften", init, NULL, &k_desc, XBOX_MOD_NEED_POKE, NULL };

const void *soften_mod(void)
{
    return &s_mod;
}

#else /* no mod API v4, or no composite in this release's map */

const void *soften_mod(void)
{
    return NULL;
}

#endif
