/*
 * stage_select_logic.h - the rules of the stage_select mod
 * (stage_select.c; openspec change stage-select-mod), pure C so
 * scripts/test_stage_select.py can drive them.
 *
 * The title (sub_00078A90) runs while game_mode is 0x81 (mode 1, its init
 * done) and picks its screen from title_substate: 0 PRESS START, 1 the main
 * menu, 2 the stage select. Nothing in the retail game sets 2. The select
 * has 40 stages, its cursor wraps mod 40, and A or START on index i starts
 * the stage when stage_enable[i] is 1 and beeps when it is 0 (38, "-----").
 * 24..27, the four boss rushes, are enabled but hang on NOW LOADING
 *. The mod keeps the cursor off those five, as cat's debug_menu
 * does for its menu: the d-pad skips over them in the way it moves. Retail
 * draws no stage names (stage_labels holds them, UTF-16), so the mod's card
 * shows the one under the cursor.
 */
#ifndef BLINX_STAGE_SELECT_LOGIC_H
#define BLINX_STAGE_SELECT_LOGIC_H

#include <stddef.h>
#include <stdint.h>

#define SSEL_STAGES       40
#define SSEL_MODE_TITLE   0x81u   /* game_mode: the title, its init done */
#define SSEL_SUB_PRESS    0u      /* title_substate: PRESS START */
#define SSEL_SUB_MENU     1u      /* the main menu */
#define SSEL_SUB_SELECT   2u      /* the stage select */
#define SSEL_LABEL_BYTES  0x40    /* one UTF-16 label in stage_labels */
#define SSEL_PADS         4       /* pad_index 0..3; 4 before PRESS START */

/* The boss rushes, enabled in the table but hanging after the pick. */
#define SSEL_BLOCK_FIRST  24
#define SSEL_BLOCK_N      4

/* The entries the cursor skips: the boss rushes and 38, the table's one 0. */
#define SSEL_UNSAFE       (0xFull << SSEL_BLOCK_FIRST | 1ull << 38)

/* The handler's steps (0x794E4, PAL 0x140DE): the d-pad edge byte moves
 * up -4, down +4, left -1, right +1; the repeat byte moves -4 on 4, +4 on
 * 8, -1 on 2, +1 on 1. Each test is its own if, so one frame can sum them;
 * the cursor then wraps once mod 40. */
#define SSEL_ROW          4

/* The card's text buffer, NUL included. */
#define SSEL_TEXT         96

/* Where a request can open the select: the title's main menu, with a pad
 * bound (the select reads pad_index's pad; at PRESS START it is 4, no
 * pad, and the menu's memory unit scan has not run). */
int ssel_can_open(uint32_t mode, uint32_t sub, uint32_t pad);

/* The select is on screen. */
int ssel_in_select(uint32_t mode, uint32_t sub);

/* 1 for an index the cursor skips (a boss rush, or 38). */
int ssel_blocked(int idx);

/* The step the handler adds this frame for a pad's edge and repeat bytes,
 * -5..5. */
int ssel_step(uint8_t edge, uint8_t repeat);

/* now itself when it is safe or out of range, else the first safe entry
 * from now in dir's way (dir < 0 down, else up), wrapping mod 40. */
int ssel_cursor_fix(int now, int dir, uint64_t unsafe);

/* Where to put the cursor before the game adds step to it, so it lands on
 * the first safe entry at or past cur + step in the step's way: cur for no
 * step or out of range. The game's own add then makes the move, so an A in
 * the same frame already reads a safe entry. */
int ssel_cursor_pre(int cur, int step, uint64_t unsafe);

/* A frame's guard: now moved off an unsafe entry in dir's way, then placed
 * for step. */
int ssel_cursor_guard(int now, int dir, int step, uint64_t unsafe);

/* The cursor to open on: the one the game left when it is a safe stage
 * (in range, not skipped, enabled), else 0 (rd1 pelura1). */
uint32_t ssel_open_cursor(uint32_t cur, const uint32_t *enable);

/* A label's UTF-16 text as ASCII (other code units as '?'), up to its NUL
 * or n bytes, into out (cap bytes, NUL included). */
void ssel_label(const uint8_t *utf16, size_t n, char *out, size_t cap);

/* The status card, title first: "Stage select\n12 rd4 kortam1". Returns
 * snprintf's length. */
int ssel_card(int idx, const char *label, char *out, size_t cap);

#endif
