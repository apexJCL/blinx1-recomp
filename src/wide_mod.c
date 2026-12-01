/*
 * wide_mod.c - the wide mod, shown to players as "Wide screen fixes"
 * (wide_mod.h; openspec change wide-mod, which moved these two out of
 * recomp_manual.c's wrappers onto hook slots).
 *
 * The toolkit's Hor+ pads the 4:3 frame out to display.aspect, but two of
 * the game's own routines still work in 4:3 (openspec change hor-cull):
 *
 * - cull: gfx_sphere_visible(x, y, z, r) is the bounding-sphere test. It
 *   projects the centre with the stored projection's _11 (cam_proj_11) and
 *   _22 and keeps the sphere only while the projected centre lies within
 *   its projected radius of the +-1 edges. The screen now shows NDC x out
 *   to +-A/(4/3), so objects past the old 4:3 edge are culled and pop in
 *   when they cross it. Scaling _11 by s = (4/3)/A for the call
 *   turns the test into |x| <= 1/s + r, the padded width, and scales the
 *   projected radius with it; _22 is untouched, as Hor+ keeps the height.
 *   The scaled value lives only for the call: the device got its copy of
 *   the matrix when it was built, so the GPU never sees it, and the other
 *   readers (the sprite placers sub_0009BF20/BF3A, _11 * 320) run outside
 *   it. The post puts it back only if nothing rewrote it meanwhile, so a
 *   projection rebuilt during the call wins. The far cull in the same
 *   function reads no _11 (the draw_distance mod's constant).
 *
 * - flare: gfx_lens_flare queues a light's flare as 2D records whose
 *   vertex z, 1.0, becomes oPos.w, so the batch lands on one whole w: the
 *   toolkit takes it for the HUD layer (nv2a_aspect_layer_w) and clips it
 *   to the 4:3 columns, cutting a flare at the old edge. Each of
 *   the records it queued gets its z one ulp up (wide_fix.c), so it draws
 *   as 3D: still centred, over the full width, moved by under 1e-4 px.
 *
 * Both are the game's behaviour at a wide aspect, not a stock-game fix, so
 * they are a mod. At 4:3 (or narrower, or without the layer) the factor is
 * 0 and both hooks return at their first test: the run is stock and the
 * mods= line leaves the mod out. That is why it is on by default, as the
 * wrappers were before (mod-connectivity rules: a mod that does nothing on
 * the stock configuration may default on).
 *
 * The main game thread is the only caller of both functions and the only
 * reader of cam_proj_11, so the pre and post share plain statics: the
 * hooks run on the calling thread, the frame callbacks on the same one,
 * and neither function calls itself. A mod that reads the projection from
 * another thread would break this.
 *
 * The addresses are config/names.toml's, so each release gets its own
 * slots (game.toml [mods] name: entries). A release whose map lacks a
 * function, or the global its hook needs, goes without that part.
 */
#include <stddef.h>
#include <stdio.h>
#include "wide_mod.h"
#include "wide_fix.h"
#include "gen/recomp_names.h"
#include "nv2a_backend_common.h"

#if defined(RECOMP_ENV_HAVE_ENHANCE_KEYS) && defined(__has_include)
#  if __has_include("mod.h")
#    include "mod.h"
#    if XBOX_MOD_API_VERSION >= 4
#      define WIDE_MOD 1
#    endif
#  endif
#endif

/* Each part needs its function and the global its hook reads. */
#if XBR_HAVE(gfx_sphere_visible)
#if XBR_HAVE(cam_proj_11)
#  define WIDE_CULL 1
#endif
#endif
#if XBR_HAVE(gfx_lens_flare)
#if XBR_HAVE(hud_2d_queue_ptr)
#  define WIDE_FLARE 1
#endif
#endif

#if defined(WIDE_MOD) && (defined(WIDE_CULL) || defined(WIDE_FLARE))

#include "enhance_menu.h"

enum { SET_ENABLE, SET_CULL, SET_FLARE, SET_N };

static const char *const k_offon[] = { "off", "on", NULL };

/* Each help fits the menu's 160-byte tooltip (enhance_menu.c). */
static const struct xbox_mod_setting k_set[SET_N] = {
    /* name, key, env, aliases, label, help, unit, kind, live, flags,
     * def, lo, hi, step, choices */
    [SET_ENABLE] = { "enable", NULL, "RECOMP_WIDE_FIX", NULL, "Wide screen fixes",
      "Apply the two settings below on a wide screen. Does nothing at 4:3.",
      NULL, XBOX_SET_ENUM, ENHANCE_LIVE, XBOX_SET_ENABLE, 1, 0, 0, 0, k_offon },
    [SET_CULL] = { "cull", NULL, NULL, NULL, "Objects at the sides",
      "Draw objects past the old 4:3 edge. Off: the game culls them there,"
      " so they pop in at the edge.",
      NULL, XBOX_SET_ENUM, ENHANCE_LIVE, 0, 1, 0, 0, 0, k_offon },
    [SET_FLARE] = { "flare", NULL, NULL, NULL, "Lens flares at the sides",
      "Let a lens flare run past the old 4:3 edge. Off: it is cut there,"
      " like the HUD.",
      NULL, XBOX_SET_ENUM, ENHANCE_LIVE, 0, 1, 0, 0, 0, k_offon },
};

static const struct xbox_mod_desc k_desc = {
    XBOX_MOD_DESC_VERSION, sizeof k_desc, "Wide screen fixes",
    "On a wide screen BLiNX 1 still culls objects and clips lens flares at"
    " the 4:3 edges. This draws them across the whole width.",
    NULL, "1", k_set, SET_N, NULL, 0
};

static const struct xbox_mod s_mod;
static const struct xbox_mod_api *s_api;

/* Guest main thread only (see the top). */
static int   s_init;
static float s_scale;           /* 0: 4:3, nothing to do */
static int   s_on, s_cull, s_flare;

static void scale_init(void)
{
    const struct nv2a_host_opts *o = nv2a_host_opts();

    s_init = 1;
    s_scale = o ? wide_cull_scale(o->aspect_w, o->aspect_h) : 0.0f;
    if (s_scale)
        fprintf(stderr, "[HORCULL] display.aspect=%u:%u: visibility side planes x%.4f\n",
                o->aspect_w, o->aspect_h, 1.0 / s_scale);
}

/* The mods= line: listed only while it changes something. */
static void report(void)
{
    s_api->active(&s_mod, s_on && s_scale && (s_cull || s_flare));
}

#ifdef WIDE_CULL
static float s_p11, s_scaled;
static int   s_cull_armed;

static void pre_cull(struct xbox_mod_call *c, void *user)
{
    (void)c;
    (void)user;
    if (!s_init)
        scale_init();
    s_cull_armed = 0;
    if (!s_on || !s_scale || !s_cull)
        return;
    s_p11 = XBOX_MOD_MEMF(s_api, XBR_VA(cam_proj_11));
    s_scaled = s_p11 * s_scale;
    XBOX_MOD_MEMF(s_api, XBR_VA(cam_proj_11)) = s_scaled;
    s_cull_armed = 1;
}

static void post_cull(struct xbox_mod_call *c, void *user)
{
    (void)c;
    (void)user;
    if (!s_cull_armed)
        return;
    s_cull_armed = 0;
    if (XBOX_MOD_MEMF(s_api, XBR_VA(cam_proj_11)) == s_scaled)
        XBOX_MOD_MEMF(s_api, XBR_VA(cam_proj_11)) = s_p11;
}
#endif

#ifdef WIDE_FLARE
static uint32_t s_flare_p;
static int      s_flare_armed;

static void pre_flare(struct xbox_mod_call *c, void *user)
{
    (void)c;
    (void)user;
    if (!s_init)
        scale_init();
    s_flare_armed = s_on && s_scale && s_flare;
    if (s_flare_armed)
        s_flare_p = XBOX_MOD_MEM32(s_api, XBR_VA(hud_2d_queue_ptr));
}

/* [p, end) is what this call queued: nothing drains or rewinds the queue
 * during gfx_lens_flare (the 2D pass reads it after the scene is built).
 * wide_flare_nudge leaves a run that went back or jumped alone. */
static void post_flare(struct xbox_mod_call *c, void *user)
{
    (void)c;
    (void)user;
    if (!s_flare_armed)
        return;
    s_flare_armed = 0;
    (void)wide_flare_nudge((uint8_t *)s_api->mem, s_flare_p,
                           XBOX_MOD_MEM32(s_api, XBR_VA(hud_2d_queue_ptr)));
}
#endif


static void on_setting(uint32_t idx, double value, void *user)
{
    (void)user;
    if (idx == SET_CULL)
        s_cull = value != 0;
    else if (idx == SET_FLARE)
        s_flare = value != 0;
    else
        return;
    report();
    s_api->log(&s_mod, "%s %s", idx == SET_CULL ? "cull" : "flare", value != 0 ? "on" : "off");
}

/* The toolkit mutes the hooks while the mod is off, and they test s_on as
 * well. Each call puts back what it changed, but only from its post: a
 * menu switch-off while gfx_sphere_visible runs mutes that post, so the
 * scaled _11 would stay, and the next call on would scale it again. Put it
 * back here then, under the post's own test (a projection rebuilt
 * meanwhile wins). The flare's nudge needs no undo: a call it misses
 * keeps the game's 4:3 clip. */
static void on_enable(int on, void *user)
{
    (void)user;
    if (on == s_on)
        return;
    s_on = on;
#ifdef WIDE_CULL
    if (!on && s_cull_armed) {
        s_cull_armed = 0;
        if (XBOX_MOD_MEMF(s_api, XBR_VA(cam_proj_11)) == s_scaled)
            XBOX_MOD_MEMF(s_api, XBR_VA(cam_proj_11)) = s_p11;
    }
#endif
    report();
    s_api->log(&s_mod, "%s", on ? "on" : "off (the game's 4:3 cull and flare)");
}

static int init(const struct xbox_mod_api *api)
{
    s_api = api;
    s_on = api->setting(&k_desc, SET_ENABLE) != 0;
    s_cull = api->setting(&k_desc, SET_CULL) != 0;
    s_flare = api->setting(&k_desc, SET_FLARE) != 0;
    /* display.aspect is fixed by now (enhance init): the first mods= line
     * already leaves the mod out at 4:3 */
    scale_init();
    report();
#ifdef WIDE_CULL
    if (!api->hook(XBR_VA(gfx_sphere_visible), pre_cull, post_cull, 0, NULL))
        return 1;
#endif
#ifdef WIDE_FLARE
    if (!api->hook(XBR_VA(gfx_lens_flare), pre_flare, post_flare, 0, NULL))
        return 1;
#endif
    api->on_enable(on_enable, NULL);
    api->on_setting(&k_desc, on_setting, NULL);
    return 0;
}

static const struct xbox_mod s_mod = {
    "wide", init, NULL, &k_desc, XBOX_MOD_NEED_HOOK | XBOX_MOD_NEED_ASPECT | XBOX_MOD_NEED_POKE,
    NULL
};

const void *wide_mod(void)
{
    return &s_mod;
}
#else /* no mod API v4, or neither part's names: the game's own code */
const void *wide_mod(void)
{
    return NULL;
}
#endif
