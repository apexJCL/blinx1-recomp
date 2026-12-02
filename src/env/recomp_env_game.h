/*
 * recomp_env_game.h - this game's own environment keys, added to the
 * toolkit's table (xboxrecomp src/platform/recomp_env.h, which includes this
 * file when RECOMP_ENV_HAVE_GAME_KEYS is defined; CMakeLists.txt sets it on
 * the recomp_env target). Same row format: X(ID, TIER, NAME, LEGACY, HELP).
 * Inventory with meanings: docs/env.md.
 */
#ifndef RECOMP_ENV_GAME_H
#define RECOMP_ENV_GAME_H

/* The pad layer (src/pad_input.c), the draw_distance mod
 * (src/draw_distance.c), the diag_clamp mod (src/diag_clamp.c), the
 * speed_readout mod (src/speed_readout.c), the soften mod
 * (src/soften_mod.c), the wide mod (src/wide_mod.c), the stage_select mod
 * (src/stage_select.c) and the model_colors mod (src/model_colors_mod.c). */
#define RECOMP_ENV_GAME_KEYS(X) \
    X(INPUT_SCRIPT,      CONFIG, "RECOMP_INPUT_SCRIPT",      NULL, "scripted pad: @preset, file or inline script") \
    X(INPUT_STRICT,      CONFIG, "RECOMP_INPUT_STRICT",      NULL, "1: a bad input script ends the run") \
    X(HOST_PAD,          CONFIG, "RECOMP_HOST_PAD",          NULL, "0/1: host gamepads in or out") \
    X(DRAW_DISTANCE,     CONFIG, "RECOMP_DRAW_DISTANCE",     NULL, "enhancements: mods.draw_distance.enable, off|on (objects drawn past the game's 400-unit cutoff)") \
    X(DRAW_DISTANCE_SCALE, CONFIG, "RECOMP_DRAW_DISTANCE_SCALE", NULL, "enhancements: mods.draw_distance.distance, 1..4 step 0.25, the cutoff as a multiple of 400 (2)") \
    X(DIAG_CLAMP,        CONFIG, "RECOMP_DIAG_CLAMP",        NULL, "enhancements: mods.diag_clamp.enable, off|on (left stick held to length 1: diagonals no faster than straight)") \
    X(SPEED_READOUT,     CONFIG, "RECOMP_SPEED_READOUT",     NULL, "enhancements: mods.speed_readout.enable, off|on (debug: Blinx's run speed on the status card)") \
    X(SOFTEN,            CONFIG, "RECOMP_SOFTEN",            NULL, "enhancements: fx.soften, on|fine|off (the game's full-frame soften: each pixel blended with its left neighbour; fine is the default)") \
    X(SOFTEN_INTENSITY,  CONFIG, "RECOMP_SOFTEN_INTENSITY",  NULL, "enhancements: fx.soften_intensity, 0..1 step 0.05, the soften's strength (1 is the game's)") \
    X(WIDE_FIX,          CONFIG, "RECOMP_WIDE_FIX",          NULL, "enhancements: mods.wide.enable, off|on (wide display.aspect: objects and lens flares past the 4:3 edges; on, nothing at 4:3)") \
    X(STAGE_SELECT,      CONFIG, "RECOMP_STAGE_SELECT",      NULL, "enhancements: mods.stage_select.enable, off|on (the title's unused stage select, opened from the in-game menu at the main menu)") \
    X(STAGE_SELECT_KEY,  CONFIG, "RECOMP_STAGE_SELECT_KEY",  NULL, "enhancements: [input.actions] stage_select.open, the bindings that open the stage select at the main menu (unbound)") \
    X(FIX_MODEL_VERTEX_COLORS, CONFIG, "RECOMP_FIX_MODEL_VERTEX_COLORS", NULL, "enhancements: mods.model_colors.enable (was fix.model_vertex_colors), on|off (a model whose command stream sets no specular colour gets 0, not a stale stack word; on is the default)") \
    X(INPUT_TRACE,       TRACE, "input",           "RECOMP_INPUT_TRACE",       "pad states, slots, rumble and file opens") \
    X(MODEL_COLORS_TRACE, TRACE, "model_colors",   NULL,                       "one [MODELCOL] line per gfx_model_build call: stale colour words, whether the stream set them, batches hit") \
    X(MODEL_COLORS_OBSERVE, DEBUG, "model_colors_observe", NULL,               "=1: the model_colors mod keeps the stale specular (census of the original)") \
    X(PAD_PEEK,          DEBUG, "pad_peek",        NULL,                       "=va:n[:x],...: guest dwords on every scripted pad poll")

/* RECOMP_DEBUG keys whose values hold commas. */
#define RECOMP_ENV_GAME_COMMA_KEYS "pad_peek",

/* Toolkit keys this game changes the default of; an explicit variable still
 * wins (recomp_env.h, RECOMP_ENV_GAME_DEFAULTS).
 *
 * DISPATCH_GATE: the XDK DirectSound in this title guards its voice lists
 * (this+0x488) with nothing but KeRaiseIrql(DISPATCH), which is exclusive
 * only on the console's one CPU. With guest threads running in parallel on
 * the host, a list can change under another user: most likely a game thread
 * edits it while the DSOUND DPC (the timer thread, through
 * KeSynchronizeExecution) walks it, or two threads edit it at once. A voice
 * is then left unlinked with Flink pointing at itself while the head still
 * reaches it, and the service loop sub_001868EB (restart from the head on a
 * self-linked node) spins at raised IRQL for good: the game freezes, audio
 * underruns, and OHCI logs "guest IRQL never dropped" (the watchdog
 * showed billions of calls to the voice method 0x001893FE). The gate makes
 * DISPATCH one-CPU again. */
#define RECOMP_ENV_GAME_DEFAULTS(D) \
    D(DISPATCH_GATE, "1")

#endif
