/*
 * stage_select.h - the stage_select mod: opens the title's unused
 * developers' stage select from the in-game menu (openspec change
 * stage-select-mod). Off by default.
 *
 * Without the layer, with a toolkit before mod API v7 (the status card),
 * or in a release whose name map lacks one of its names, stage_select_mod
 * is NULL and the title is never touched.
 */
#ifndef BLINX_STAGE_SELECT_H
#define BLINX_STAGE_SELECT_H

/* The table entry main.c registers before xbox_enhance_init; NULL when
 * the mod is not built. */
const void *stage_select_mod(void);

#endif
