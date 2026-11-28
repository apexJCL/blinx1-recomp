/*
 * soften_mod.h - the soften mod: fx.soften and fx.soften_intensity on the
 * menu's Mods page as "Soften filter", live (openspec change soften-mod).
 * On by default; stock at scale 1 with its defaults.
 *
 * Without the layer, or with a toolkit before mod API v4, soften_mod is
 * NULL and the game's soften is never touched.
 */
#ifndef BLINX_SOFTEN_MOD_H
#define BLINX_SOFTEN_MOD_H

/* The table entry main.c registers before xbox_enhance_init; NULL when
 * the mod API v4 is not built or this release lacks the composite's names. */
const void *soften_mod(void);

#endif
