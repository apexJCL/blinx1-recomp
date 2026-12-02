/*
 * model_colors_mod.c - the model_colors mod, shown to players as "Model
 * colour fix" (model_colors_mod.h; openspec change model-colors-mod, which
 * moved fix.model_vertex_colors off its recomp_manual.c wrapper onto a
 * hook slot).
 *
 * gfx_model_build (sub_000971F0 in NTSC) writes a model's 108-byte vertices
 * from a 16-bit command stream. Its 0x10-0x1F commands load the diffuse
 * (bit 0) and specular (bit 2) colours into two locals, [esp+0x2C] and
 * [esp+0x28] after its 0x7C-byte frame and four pushes. The prologue sets
 * neither, and the loop reads both before the first command, so a stream
 * with no specular command stamps whatever the stack held into the +0x18
 * of every vertex of its primitives without flag 0x200, and flags their
 * batches 0x100 when that word is nonzero. The vertex shader multiplies
 * that colour by the point lights (oD1, its alpha the power), so the stale
 * word is drawn.
 *
 * On the console the slot must hold a near-zero word: the hardware
 * captures match a zero specular. Here it holds whatever an
 * earlier call left at that depth (0x003AE660 on stage 2-2, a pointer
 * sub_0009C970 passes to sub_00091460), which draws the 2-2 floater cyan
 * where hardware is blue, with a black blotch on its side. Why our stack
 * differs there is the tracker item.
 *
 * On (the default, an exception to opt-in for a bug the Xbox hides) the
 * pre zeroes the slot before the game's body runs: what a stream that sets
 * specular to 0 gives. A stream that sets specular overwrites the zero, and
 * fixed-function fog, which rides in the specular alpha of other draws, is
 * untouched. Off, the toolkit mutes the hook and the original runs. On is
 * the reference the goldens hold (game.toml [golden] enhance_stock), so the
 * mod tells the mods= token it is idle: a golden run keeps it on.
 *
 * The diffuse local is left alone: its stale words are mostly 0, 2 and
 * stack addresses, and zeroing it changed nothing measurable (
 * The tracker item's census).
 *
 * RECOMP_TRACE=model_colors logs one [MODELCOL] line per call (the census
 *): the stale words, whether the stream set each colour, and in
 * NTSC the model slot and how many of its batches and vertices the stale
 * words reached. RECOMP_DEBUG=model_colors_observe=1 keeps the stale
 * word (the hook stays, the slot is not zeroed), so a census sees the
 * original's stack and batches.
 *
 * gfx_model_build has one caller (sub_0009C970, the model load's builder),
 * on the loading thread; the pre and post share plain statics, as it never
 * calls itself.
 */
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include "model_colors_mod.h"
#include "recomp_env.h"
#include "gen/recomp_names.h"

#if defined(RECOMP_ENV_HAVE_ENHANCE_KEYS) && defined(__has_include)
#  if __has_include("mod.h")
#    include "mod.h"
#    if XBOX_MOD_API_VERSION >= 4
#      define MODEL_COLORS_MOD 1
#    endif
#  endif
#endif

/* The names scanner counts a use as guarded only under plain, nested
 * "#if XBR_HAVE(name)" lines, so every name read below sits inside its own:
 * a release without the builder or its slot gets model_colors_mod() == NULL,
 * and one without the census's extras logs the specular words alone. */
#if defined(MODEL_COLORS_MOD)
#if XBR_HAVE(gfx_model_build)
#if XBR_HAVE(gfx_model_build_spec_slot)
#define MODEL_COLORS_BUILT 1

#include "enhance_menu.h"

enum { SET_ENABLE, SET_N };

/* The key fix.model_vertex_colors (a bool) had before it was a mod. */
static const char *const k_alias[] = { "fix.model_vertex_colors", NULL };

/* Each help fits the menu's 160-byte tooltip (enhance_menu.c). */
static const struct xbox_mod_setting k_set[SET_N] = {
    /* name, key, env, aliases, label, help, unit, kind, live, flags,
     * def, lo, hi, step, choices */
    [SET_ENABLE] = { "enable", NULL, "RECOMP_FIX_MODEL_VERTEX_COLORS", k_alias, "Model colour fix",
      "Models that set no shine colour get none, as on the Xbox. Off: some draw a stray"
      " tint (the 2-2 floater turns cyan). Applies from the next stage load.",
      NULL, XBOX_SET_BOOL, ENHANCE_LIVE, XBOX_SET_ENABLE, 1, 0, 1, 0, NULL },
};

static const struct xbox_mod_desc k_desc = {
    XBOX_MOD_DESC_VERSION, sizeof k_desc, "Model colour fix",
    "BLiNX 1 leaves a model's shine colour unset when its data sets none; the"
    " Xbox happens to hold 0 there. This sets 0, so lit models keep their"
    " console colours.",
    NULL, "1", k_set, SET_N, NULL, 0
};

static const struct xbox_mod s_mod;
static const struct xbox_mod_api *s_api;

static int s_trace, s_observe;

/* The census's pre state, for the post (one caller, never nested). */
static struct {
    uint32_t esp, spec, diff, arg, stream, model, b0, vbuf, v0;
    int armed;
} s_call;
static uint32_t s_seq;

static uint32_t slot_spec(uint32_t esp)
{
    return esp - XBR_VAL(gfx_model_build_spec_slot);
}

/* What the census adds after a call: whether the stream set the diffuse
 * local, and how many batches and vertices the stale words reached. */
struct census {
    uint32_t batches, hit, verts, vspec, vdiff;
    int diff_set;
};

/* The census's extras, NTSC only: the diffuse local, the model slot, the
 * batch table and the vertex buffers. */
#if XBR_HAVE(gfx_model_build_diff_slot)
#if XBR_HAVE(gfx_model_index)
#if XBR_HAVE(gfx_model_batch_count)
#if XBR_HAVE(gfx_model_batches)
#if XBR_HAVE(gfx_model_vtx_count)
#if XBR_HAVE(gfx_model_vtx_buf)
#if XBR_HAVE(gfx_model_vtx_bases)
#define MODEL_COLORS_CENSUS 1

static uint32_t slot_diff(uint32_t esp)
{
    return esp - XBR_VAL(gfx_model_build_diff_slot);
}

static void census_pre(uint32_t esp)
{
    s_call.diff = XBOX_MOD_MEM32(s_api, slot_diff(esp));
    s_call.model = XBOX_MOD_MEM32(s_api, XBR_VA(gfx_model_index));
    s_call.b0 = XBOX_MOD_MEM32(s_api, XBR_VA(gfx_model_batch_count));
    s_call.vbuf = XBOX_MOD_MEM32(s_api, XBR_VA(gfx_model_vtx_buf));
    s_call.v0 = XBOX_MOD_MEM32(s_api, XBR_VA(gfx_model_vtx_count));
}

static void census_post(struct census *o)
{
    uint32_t b1, v1;

    o->diff_set = XBOX_MOD_MEM32(s_api, slot_diff(s_call.esp)) != s_call.diff;
    /* The batches this call added, 0x20 bytes each; flag 0x100 at +4 marks
     * one whose specular was nonzero. */
    b1 = XBOX_MOD_MEM32(s_api, XBR_VA(gfx_model_batch_count));
    o->batches = b1 - s_call.b0;
    for (uint32_t i = s_call.b0; i < b1 && i - s_call.b0 < 4096; i++)
        if (XBOX_MOD_MEM32(s_api, XBR_VA(gfx_model_batches) + 0x20 * i + 4) & 0x100)
            o->hit++;
    /* The vertices it wrote that carry a stale word: specular at +0x18,
     * diffuse at +0x14. A call that moved to the other buffer (the count
     * went back) is not scanned. */
    v1 = XBOX_MOD_MEM32(s_api, XBR_VA(gfx_model_vtx_count));
    if (v1 >= s_call.v0 && v1 - s_call.v0 <= 0xAFB0 &&
        XBOX_MOD_MEM32(s_api, XBR_VA(gfx_model_vtx_buf)) == s_call.vbuf) {
        uint32_t v = XBOX_MOD_MEM32(s_api, XBR_VA(gfx_model_vtx_bases) + 16 * s_call.vbuf) +
                     0x6C * s_call.v0;
        o->verts = v1 - s_call.v0;
        for (uint32_t k = 0; k < o->verts; k++, v += 0x6C) {
            if (s_call.spec && XBOX_MOD_MEM32(s_api, v + 0x18) == s_call.spec)
                o->vspec++;
            if (s_call.diff && !o->diff_set && XBOX_MOD_MEM32(s_api, v + 0x14) == s_call.diff)
                o->vdiff++;
        }
    }
}
#endif
#endif
#endif
#endif
#endif
#endif
#endif

#ifndef MODEL_COLORS_CENSUS
static void census_pre(uint32_t esp)
{
    (void)esp;
}

static void census_post(struct census *o)
{
    (void)o;
}
#endif

static void pre_build(struct xbox_mod_call *c, void *user)
{
    (void)user;
    if (s_trace) {
        s_call.esp = c->esp;
        s_call.spec = XBOX_MOD_MEM32(s_api, slot_spec(c->esp));
        s_call.arg = XBOX_MOD_ARG32(s_api, c, 0);
        s_call.stream = s_call.arg ? XBOX_MOD_MEM32(s_api, s_call.arg + 4) : 0;
        census_pre(c->esp);
        s_call.armed = 1;
    }
    if (!s_observe)
        XBOX_MOD_MEM32(s_api, slot_spec(c->esp)) = 0;
}

/* The slots still hold what the pre saw when no command loaded them (a
 * command that loads the same word reads as none: harmless for a census).
 * The callee's frame is above the caller's esp, so nothing after the
 * return has written there yet. */
static void post_build(struct xbox_mod_call *c, void *user)
{
    struct census o = { 0, 0, 0, 0, 0, -1 };
    uint32_t spec_now;

    (void)c;
    (void)user;
    if (!s_call.armed)
        return;
    s_call.armed = 0;
    spec_now = XBOX_MOD_MEM32(s_api, slot_spec(s_call.esp));
    census_post(&o);
    fprintf(stderr,
            "[MODELCOL] n=%u model=%u arg=%08x stream=%08x spec=%08x spec_set=%d"
            " diff=%08x diff_set=%d batches=%u b100=%u verts=%u vspec=%u vdiff=%u fix=%d\n",
            s_seq++, s_call.model, s_call.arg, s_call.stream, s_call.spec,
            spec_now != (s_observe ? s_call.spec : 0u), s_call.diff, o.diff_set, o.batches,
            o.hit, o.verts, o.vspec, o.vdiff, !s_observe);
}

static void on_enable(int on, void *user)
{
    (void)user;
    s_api->log(&s_mod, "%s", on ? "on" : "off (the game's unset specular)");
}

static int init(const struct xbox_mod_api *api)
{
    const char *e;

    s_api = api;
    e = recomp_env(RENV_MODEL_COLORS_TRACE);
    s_trace = e && *e && *e != '0';
    e = recomp_env(RENV_MODEL_COLORS_OBSERVE);
    s_observe = e && *e && *e != '0';
    /* On is the stock reference (the goldens'), so the mods= token lists
     * only observe, which keeps the stale word and is never a golden; off
     * shows as the enable key's own [ENHANCE] line. */
    api->active(&s_mod, s_observe);
    if (!api->hook(XBR_VA(gfx_model_build), pre_build, s_trace ? post_build : NULL, 0, NULL))
        return 1;
    api->on_enable(on_enable, NULL);
    if (s_observe)
        api->log(&s_mod, "observe: the stale specular is kept");
    return 0;
}

static const struct xbox_mod s_mod = {
    "model_colors", init, NULL, &k_desc, XBOX_MOD_NEED_HOOK | XBOX_MOD_NEED_POKE, NULL
};

const void *model_colors_mod(void)
{
    return &s_mod;
}
#endif
#endif
#endif

#ifndef MODEL_COLORS_BUILT /* no mod API v4, or no names: the game's own builder */
const void *model_colors_mod(void)
{
    return NULL;
}
#endif
