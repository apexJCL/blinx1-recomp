/*
 * wide_mod.h - the wide mod: the game's own culls and layers at a wide
 * display.aspect, on the menu's Mods page as "Wide screen fixes" (openspec
 * change wide-mod). Its switch follows display.aspect: on when wider than
 * 4:3, off at 4:3 (openspec change wide-follows-aspect).
 *
 * Without the layer, with a toolkit before mod API v4, or in a release
 * whose map lacks both functions, wide_mod is NULL and the game's code
 * runs as it is.
 */
#ifndef BLINX_WIDE_MOD_H
#define BLINX_WIDE_MOD_H

/* The table entry main.c registers before xbox_enhance_init. */
const void *wide_mod(void);

#endif
