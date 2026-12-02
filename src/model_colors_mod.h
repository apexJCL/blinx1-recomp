/*
 * model_colors_mod.h - the model_colors mod: a model whose command stream
 * sets no specular colour gets 0, not a stale stack word (
 * openspec change model-colors-mod). Shown as "Model colour fix" on the
 * menu's Mods page; on by default.
 *
 * Without the layer, with a toolkit before mod API v4, or in a release
 * whose map lacks gfx_model_build or its slot, model_colors_mod is NULL
 * and the game's builder runs as it is.
 */
#ifndef BLINX_MODEL_COLORS_MOD_H
#define BLINX_MODEL_COLORS_MOD_H

/* The table entry main.c registers before xbox_enhance_init. */
const void *model_colors_mod(void);

#endif
