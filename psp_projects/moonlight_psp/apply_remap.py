#!/usr/bin/env python3
"""Apply the PSP full-input mapper patch to a clean Moonlight-PSP checkout.

The upstream checkout is pinned by the workflow. This script intentionally fails
closed if source anchors change, rather than silently producing a partial build.
"""
from pathlib import Path
import argparse
import re
import sys

def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected one source anchor, found {count}")
    return source.replace(old, new, 1)

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-dir", required=True)
    args = parser.parse_args()
    root = Path(args.repo_dir)

    h_path = root / "include/input.h"
    c_path = root / "src/input.c"
    ui_path = root / "src/button_mapping_ui.cpp"

    header = h_path.read_text(encoding="utf-8")
    input_c = c_path.read_text(encoding="utf-8")

    old_header = """typedef struct {
    /* Raw file-format version. Missing/old files are migrated at load. */
    uint32_t version;
    /* Combo modifier button. Default: PSP_CTRL_LTRIGGER. */
    uint32_t modifier_button;
    /* Right stick source:
     *   0 = modifier + mapped buttons
     *   1 = modifier + analog nub
     */
    uint32_t right_stick_mode;
    /* Virtual L2 trigger (left analog trigger 0xFF) */
    uint32_t l2_button;      /* default: PSP_CTRL_LEFT */
    /* Virtual R2 trigger (right analog trigger 0xFF) */
    uint32_t r2_button;      /* default: PSP_CTRL_RIGHT */
    /* Right stick directions when right_stick_mode == 0 */
    uint32_t rs_up_button;   /* default: PSP_CTRL_TRIANGLE */
    uint32_t rs_down_button; /* default: PSP_CTRL_CROSS    */
    uint32_t rs_left_button; /* default: PSP_CTRL_SQUARE   */
    uint32_t rs_right_button;/* default: PSP_CTRL_CIRCLE   */
    /* L3 / R3 (stick clicks) */
    uint32_t l3_button;      /* default: PSP_CTRL_DOWN */
    uint32_t r3_button;      /* default: PSP_CTRL_UP   */
} ButtonMapping;

#define BUTTON_MAPPING_VERSION          2u
#define RIGHT_STICK_MODE_BUTTONS        0u
#define RIGHT_STICK_MODE_ANALOG_NUB     1u
"""
    new_header = """/*
 * Complete PSP-to-host mapping. Xbox targets use Moonlight's standard
 * gamepad buttonFlags; trigger targets are represented by the special
 * values below and emitted as analog trigger values.
 */
#define PSP_MAP_COUNT 12u
#define PSP_MAP_CROSS 0u
#define PSP_MAP_CIRCLE 1u
#define PSP_MAP_SQUARE 2u
#define PSP_MAP_TRIANGLE 3u
#define PSP_MAP_UP 4u
#define PSP_MAP_DOWN 5u
#define PSP_MAP_LEFT 6u
#define PSP_MAP_RIGHT 7u
#define PSP_MAP_L 8u
#define PSP_MAP_R 9u
#define PSP_MAP_START 10u
#define PSP_MAP_SELECT 11u

#define BUTTON_MAPPING_PROFILE_XBOX 0u
#define BUTTON_MAPPING_PROFILE_MOBILE 1u

#define XBOX_MAP_NONE 0u
#define XBOX_MAP_DPAD_UP 0x0001u
#define XBOX_MAP_DPAD_DOWN 0x0002u
#define XBOX_MAP_DPAD_LEFT 0x0004u
#define XBOX_MAP_DPAD_RIGHT 0x0008u
#define XBOX_MAP_START 0x0010u
#define XBOX_MAP_BACK 0x0020u
#define XBOX_MAP_L3 0x0040u
#define XBOX_MAP_R3 0x0080u
#define XBOX_MAP_LB 0x0100u
#define XBOX_MAP_RB 0x0200u
#define XBOX_MAP_GUIDE 0x0400u
#define XBOX_MAP_A 0x1000u
#define XBOX_MAP_B 0x2000u
#define XBOX_MAP_X 0x4000u
#define XBOX_MAP_Y 0x8000u
#define XBOX_MAP_LT 0x10000u
#define XBOX_MAP_RT 0x20000u

#define XBOX_STICK_LEFT 0u
#define XBOX_STICK_RIGHT 1u
#define XBOX_STICK_DISABLED 2u

typedef struct {
    /* The first eleven fields preserve the v2 savedata layout. */
    uint32_t version;
    uint32_t modifier_button;
    uint32_t right_stick_mode;
    uint32_t l2_button;
    uint32_t r2_button;
    uint32_t rs_up_button;
    uint32_t rs_down_button;
    uint32_t rs_left_button;
    uint32_t rs_right_button;
    uint32_t l3_button;
    uint32_t r3_button;

    /* One output assignment for every physical PSP digital input. */
    uint32_t profile;
    uint32_t xbox_button_map[PSP_MAP_COUNT];
    uint32_t xbox_stick_target;

    /* Mobile profile uses normalized 0..1000 coordinates. */
    uint16_t mobile_x[PSP_MAP_COUNT];
    uint16_t mobile_y[PSP_MAP_COUNT];
    uint32_t mobile_buttons_enabled;
    uint16_t mobile_stick_x;
    uint16_t mobile_stick_y;
    uint16_t mobile_stick_radius;
} ButtonMapping;

#define BUTTON_MAPPING_VERSION          3u
#define RIGHT_STICK_MODE_BUTTONS        0u
#define RIGHT_STICK_MODE_ANALOG_NUB     1u
"""
    header = replace_once(header, old_header, new_header, "input.h ButtonMapping")
    input_c = replace_once(
        input_c,
        """typedef struct {
    uint32_t l2_button;
    uint32_t r2_button;
    uint32_t rs_up_button;
    uint32_t rs_down_button;
    uint32_t rs_left_button;
    uint32_t rs_right_button;
    uint32_t l3_button;
    uint32_t r3_button;
} ButtonMappingV1;
""",
        """typedef struct {
    uint32_t l2_button;
    uint32_t r2_button;
    uint32_t rs_up_button;
    uint32_t rs_down_button;
    uint32_t rs_left_button;
    uint32_t rs_right_button;
    uint32_t l3_button;
    uint32_t r3_button;
} ButtonMappingV1;

/* Previous public v2 raw-struct layout (11 u32 fields). */
typedef struct {
    uint32_t version;
    uint32_t modifier_button;
    uint32_t right_stick_mode;
    uint32_t l2_button;
    uint32_t r2_button;
    uint32_t rs_up_button;
    uint32_t rs_down_button;
    uint32_t rs_left_button;
    uint32_t rs_right_button;
    uint32_t l3_button;
    uint32_t r3_button;
} ButtonMappingV2;
""",
        "input.c savedata migration structs",
    )

    old_defaults = """static void set_default_mapping(void)
{
    memset(&g_mapping, 0, sizeof(g_mapping));
    g_mapping.version          = BUTTON_MAPPING_VERSION;
    g_mapping.modifier_button  = PSP_CTRL_LTRIGGER;
    g_mapping.right_stick_mode = RIGHT_STICK_MODE_BUTTONS;
    g_mapping.l2_button        = PSP_CTRL_LEFT;
    g_mapping.r2_button        = PSP_CTRL_RIGHT;
    g_mapping.rs_up_button     = PSP_CTRL_TRIANGLE;
    g_mapping.rs_down_button   = PSP_CTRL_CROSS;
    g_mapping.rs_left_button   = PSP_CTRL_SQUARE;
    g_mapping.rs_right_button  = PSP_CTRL_CIRCLE;
    g_mapping.l3_button        = PSP_CTRL_DOWN;
    g_mapping.r3_button        = PSP_CTRL_UP;
}
"""
    new_defaults = """static void set_default_mapping(void)
{
    static const uint32_t default_xbox[PSP_MAP_COUNT] = {
        XBOX_MAP_A, XBOX_MAP_B, XBOX_MAP_X, XBOX_MAP_Y,
        XBOX_MAP_DPAD_UP, XBOX_MAP_DPAD_DOWN, XBOX_MAP_DPAD_LEFT,
        XBOX_MAP_DPAD_RIGHT, XBOX_MAP_LB, XBOX_MAP_RB,
        XBOX_MAP_START, XBOX_MAP_BACK
    };
    static const uint16_t default_x[PSP_MAP_COUNT] = {
        840, 930, 750, 840, 250, 250, 150, 350, 100, 900, 500, 500
    };
    static const uint16_t default_y[PSP_MAP_COUNT] = {
        760, 630, 630, 500, 430, 820, 625, 625, 150, 150, 930, 80
    };
    unsigned int i;

    memset(&g_mapping, 0, sizeof(g_mapping));
    g_mapping.version          = BUTTON_MAPPING_VERSION;
    g_mapping.modifier_button  = PSP_CTRL_LTRIGGER;
    g_mapping.right_stick_mode = RIGHT_STICK_MODE_BUTTONS;
    g_mapping.l2_button        = PSP_CTRL_LEFT;
    g_mapping.r2_button        = PSP_CTRL_RIGHT;
    g_mapping.rs_up_button     = PSP_CTRL_TRIANGLE;
    g_mapping.rs_down_button   = PSP_CTRL_CROSS;
    g_mapping.rs_left_button   = PSP_CTRL_SQUARE;
    g_mapping.rs_right_button  = PSP_CTRL_CIRCLE;
    g_mapping.l3_button        = PSP_CTRL_DOWN;
    g_mapping.r3_button        = PSP_CTRL_UP;

    g_mapping.profile = BUTTON_MAPPING_PROFILE_XBOX;
    g_mapping.xbox_stick_target = XBOX_STICK_LEFT;
    g_mapping.mobile_buttons_enabled = (1u << PSP_MAP_COUNT) - 1u;
    for (i = 0; i < PSP_MAP_COUNT; ++i) {
        g_mapping.xbox_button_map[i] = default_xbox[i];
        g_mapping.mobile_x[i] = default_x[i];
        g_mapping.mobile_y[i] = default_y[i];
    }
    /* Default virtual mobile joystick: left-hand lower quadrant. */
    g_mapping.mobile_stick_x = 210;
    g_mapping.mobile_stick_y = 690;
    g_mapping.mobile_stick_radius = 120;
}
"""
    input_c = replace_once(input_c, old_defaults, new_defaults, "default map")

    output_support = """static int mapping_output_supported(uint32_t output)
{
    switch (output) {
        case XBOX_MAP_NONE:
        case XBOX_MAP_DPAD_UP:
        case XBOX_MAP_DPAD_DOWN:
        case XBOX_MAP_DPAD_LEFT:
        case XBOX_MAP_DPAD_RIGHT:
        case XBOX_MAP_START:
        case XBOX_MAP_BACK:
        case XBOX_MAP_L3:
        case XBOX_MAP_R3:
        case XBOX_MAP_LB:
        case XBOX_MAP_RB:
        case XBOX_MAP_GUIDE:
        case XBOX_MAP_A:
        case XBOX_MAP_B:
        case XBOX_MAP_X:
        case XBOX_MAP_Y:
        case XBOX_MAP_LT:
        case XBOX_MAP_RT:
            return 1;
        default:
            return 0;
    }
}

"""
    input_c = replace_once(
        input_c,
        "static int legacy_mapping_is_factory_default(const ButtonMappingV1 *m)\n",
        output_support + "static int legacy_mapping_is_factory_default(const ButtonMappingV1 *m)\n",
        "insert output validation helper",
    )

    input_c = replace_once(
        input_c,
        """    sanitize_mapping_button(&g_mapping.r3_button,       PSP_CTRL_UP,       "R3");
}
""",
        """    sanitize_mapping_button(&g_mapping.r3_button,       PSP_CTRL_UP,       "R3");

    if (g_mapping.profile > BUTTON_MAPPING_PROFILE_MOBILE)
        g_mapping.profile = BUTTON_MAPPING_PROFILE_XBOX;
    if (g_mapping.xbox_stick_target > XBOX_STICK_DISABLED)
        g_mapping.xbox_stick_target = XBOX_STICK_LEFT;

    {
        unsigned int i;
        for (i = 0; i < PSP_MAP_COUNT; ++i) {
            if (!mapping_output_supported(g_mapping.xbox_button_map[i]))
                g_mapping.xbox_button_map[i] = XBOX_MAP_NONE;
            if (g_mapping.mobile_x[i] > 1000) g_mapping.mobile_x[i] = 1000;
            if (g_mapping.mobile_y[i] > 1000) g_mapping.mobile_y[i] = 1000;
        }
    }
    g_mapping.mobile_buttons_enabled &= ((1u << PSP_MAP_COUNT) - 1u);
    if (g_mapping.mobile_stick_x > 1000) g_mapping.mobile_stick_x = 1000;
    if (g_mapping.mobile_stick_y > 1000) g_mapping.mobile_stick_y = 1000;
    if (g_mapping.mobile_stick_radius > 350) g_mapping.mobile_stick_radius = 350;
}
""",
        "mapping sanitization",
    )

    input_c = replace_once(
        input_c,
        """    if (read_len == (int)sizeof(ButtonMappingV1)) {
        ButtonMappingV1 legacy;
        memcpy(&legacy, &g_mapping, sizeof(legacy));
        if (legacy_mapping_is_factory_default(&legacy)) {
            set_default_mapping();
            diag_log_write("INP", "Migrated legacy factory map.cfg to v2 defaults");
        } else {
            set_default_mapping();
            g_mapping.l2_button       = legacy.l2_button;
            g_mapping.r2_button       = legacy.r2_button;
            g_mapping.rs_up_button    = legacy.rs_up_button;
            g_mapping.rs_down_button  = legacy.rs_down_button;
            g_mapping.rs_left_button  = legacy.rs_left_button;
            g_mapping.rs_right_button = legacy.rs_right_button;
            g_mapping.l3_button       = legacy.l3_button;
            g_mapping.r3_button       = legacy.r3_button;
            diag_log_write("INP", "Loaded legacy custom map.cfg (%d bytes)", read_len);
        }
    } else if (read_len != (int)sizeof(g_mapping)) {
""",
        """    if (read_len == (int)sizeof(ButtonMappingV1)) {
        ButtonMappingV1 legacy;
        memcpy(&legacy, &g_mapping, sizeof(legacy));
        if (legacy_mapping_is_factory_default(&legacy)) {
            set_default_mapping();
            diag_log_write("INP", "Migrated legacy factory map.cfg to v3 defaults");
        } else {
            set_default_mapping();
            g_mapping.l2_button       = legacy.l2_button;
            g_mapping.r2_button       = legacy.r2_button;
            g_mapping.rs_up_button    = legacy.rs_up_button;
            g_mapping.rs_down_button  = legacy.rs_down_button;
            g_mapping.rs_left_button  = legacy.rs_left_button;
            g_mapping.rs_right_button = legacy.rs_right_button;
            g_mapping.l3_button       = legacy.l3_button;
            g_mapping.r3_button       = legacy.r3_button;
            diag_log_write("INP", "Loaded legacy custom map.cfg (%d bytes)", read_len);
        }
    } else if (read_len == (int)sizeof(ButtonMappingV2)) {
        ButtonMappingV2 legacy;
        memcpy(&legacy, &g_mapping, sizeof(legacy));
        set_default_mapping();
        g_mapping.modifier_button = legacy.modifier_button;
        g_mapping.right_stick_mode = legacy.right_stick_mode;
        g_mapping.l2_button = legacy.l2_button;
        g_mapping.r2_button = legacy.r2_button;
        g_mapping.rs_up_button = legacy.rs_up_button;
        g_mapping.rs_down_button = legacy.rs_down_button;
        g_mapping.rs_left_button = legacy.rs_left_button;
        g_mapping.rs_right_button = legacy.rs_right_button;
        g_mapping.l3_button = legacy.l3_button;
        g_mapping.r3_button = legacy.r3_button;
        diag_log_write("INP", "Migrated v2 map.cfg (%d bytes) to v3 defaults", read_len);
    } else if (read_len != (int)sizeof(g_mapping)) {
""",
        "map.cfg v1/v2 migration",
    )

    old_translate = """static uint16_t translate_buttons(uint32_t psp_buttons)
{
    uint16_t flags = 0;

    if (psp_buttons & PSP_CTRL_CROSS)    flags |= ML_A;
    if (psp_buttons & PSP_CTRL_CIRCLE)   flags |= ML_B;
    if (psp_buttons & PSP_CTRL_SQUARE)   flags |= ML_X;
    if (psp_buttons & PSP_CTRL_TRIANGLE) flags |= ML_Y;
    if (psp_buttons & PSP_CTRL_START)    flags |= ML_START;
    if (psp_buttons & PSP_CTRL_SELECT)   flags |= ML_BACK;
    if (psp_buttons & PSP_CTRL_LTRIGGER) flags |= ML_LB;
    if (psp_buttons & PSP_CTRL_RTRIGGER) flags |= ML_RB;
    if (psp_buttons & PSP_CTRL_UP)       flags |= ML_DPAD_UP;
    if (psp_buttons & PSP_CTRL_DOWN)     flags |= ML_DPAD_DOWN;
    if (psp_buttons & PSP_CTRL_LEFT)     flags |= ML_DPAD_LEFT;
    if (psp_buttons & PSP_CTRL_RIGHT)    flags |= ML_DPAD_RIGHT;

    return flags;
}
"""
    new_translate = """static uint16_t translate_buttons(uint32_t psp_buttons, uint8_t *lt, uint8_t *rt)
{
    static const uint32_t masks[PSP_MAP_COUNT] = {
        PSP_CTRL_CROSS, PSP_CTRL_CIRCLE, PSP_CTRL_SQUARE, PSP_CTRL_TRIANGLE,
        PSP_CTRL_UP, PSP_CTRL_DOWN, PSP_CTRL_LEFT, PSP_CTRL_RIGHT,
        PSP_CTRL_LTRIGGER, PSP_CTRL_RTRIGGER, PSP_CTRL_START, PSP_CTRL_SELECT
    };
    uint16_t flags = 0;
    unsigned int i;

    if (lt) *lt = 0;
    if (rt) *rt = 0;
    for (i = 0; i < PSP_MAP_COUNT; ++i) {
        uint32_t output;
        if (!(psp_buttons & masks[i])) continue;
        output = g_mapping.xbox_button_map[i];
        if (output == XBOX_MAP_LT) {
            if (lt) *lt = 0xFF;
        } else if (output == XBOX_MAP_RT) {
            if (rt) *rt = 0xFF;
        } else {
            flags |= (uint16_t)output;
        }
    }
    return flags;
}
"""
    input_c = replace_once(input_c, old_translate, new_translate, "custom Xbox button translation")

    touch_code = """/* Sunshine touchscreen events use the Moonlight SS_TOUCH_PACKET extension. */
#define CTRL_CHANNEL_TOUCH 0x05
#define SS_TOUCH_MAGIC 0x55000002u
#define TOUCH_EVENT_DOWN 0x01u
#define TOUCH_EVENT_UP   0x02u
#define TOUCH_EVENT_MOVE 0x03u

static int g_mobile_stick_active = 0;
static float g_mobile_stick_last_x = 0.0f;
static float g_mobile_stick_last_y = 0.0f;

static void put_le_float(uint8_t *dst, float value)
{
    uint32_t bits;
    memcpy(&bits, &value, sizeof(bits));
    put_le32(dst, bits);
}

static float clamp_touch_coord(float value)
{
    if (value < 0.0f) return 0.0f;
    if (value > 1.0f) return 1.0f;
    return value;
}

static void send_touch_event(uint8_t event_type, uint32_t pointer_id,
                             float x, float y, float pressure)
{
    uint8_t pkt[36];
    memset(pkt, 0, sizeof(pkt));
    put_be32(&pkt[0], 32);                 /* payload size, excluding size field */
    put_le32(&pkt[4], SS_TOUCH_MAGIC);
    pkt[8] = event_type;
    put_le16(&pkt[10], 0xFFFF);             /* unknown display rotation */
    put_le32(&pkt[12], pointer_id);
    put_le_float(&pkt[16], clamp_touch_coord(x));
    put_le_float(&pkt[20], clamp_touch_coord(y));
    put_le_float(&pkt[24], pressure);
    put_le_float(&pkt[28], 0.0f);           /* contact area major */
    put_le_float(&pkt[32], 0.0f);           /* contact area minor */
    control_stream_send_input(pkt, sizeof(pkt), CTRL_CHANNEL_TOUCH);
}

static void send_mobile_inputs(const SceCtrlData *pad)
{
    static const uint32_t masks[PSP_MAP_COUNT] = {
        PSP_CTRL_CROSS, PSP_CTRL_CIRCLE, PSP_CTRL_SQUARE, PSP_CTRL_TRIANGLE,
        PSP_CTRL_UP, PSP_CTRL_DOWN, PSP_CTRL_LEFT, PSP_CTRL_RIGHT,
        PSP_CTRL_LTRIGGER, PSP_CTRL_RTRIGGER, PSP_CTRL_START, PSP_CTRL_SELECT
    };
    unsigned int i;

    /* Each physical button owns a stable pointer ID, allowing multi-touch. */
    for (i = 0; i < PSP_MAP_COUNT; ++i) {
        uint32_t bit = (1u << i);
        int enabled = (g_mapping.mobile_buttons_enabled & bit) != 0;
        int now_down = enabled && ((pad->Buttons & masks[i]) != 0);
        int was_down = enabled && ((g_prev.Buttons & masks[i]) != 0);
        if (now_down != was_down) {
            float x = (float)g_mapping.mobile_x[i] / 1000.0f;
            float y = (float)g_mapping.mobile_y[i] / 1000.0f;
            send_touch_event(now_down ? TOUCH_EVENT_DOWN : TOUCH_EVENT_UP,
                             (uint32_t)i, x, y, now_down ? 1.0f : 0.0f);
        }
    }

    /* The PSP nub can act as a held virtual touchscreen joystick. */
    {
        int dx = (int)pad->Lx - 128;
        int dy = (int)pad->Ly - 128;
        int active = (dx > 10 || dx < -10 || dy > 10 || dy < -10);
        float radius = (float)g_mapping.mobile_stick_radius / 1000.0f;
        if (g_mapping.mobile_stick_radius == 0) active = 0;
        float x = (float)g_mapping.mobile_stick_x / 1000.0f;
        float y = (float)g_mapping.mobile_stick_y / 1000.0f;

        if (active) {
            x = clamp_touch_coord(x + ((float)dx / 127.0f) * radius);
            y = clamp_touch_coord(y + ((float)dy / 127.0f) * radius);
            send_touch_event(g_mobile_stick_active ? TOUCH_EVENT_MOVE : TOUCH_EVENT_DOWN,
                             16u, x, y, 1.0f);
            g_mobile_stick_active = 1;
            g_mobile_stick_last_x = x;
            g_mobile_stick_last_y = y;
        } else if (g_mobile_stick_active) {
            send_touch_event(TOUCH_EVENT_UP, 16u,
                             g_mobile_stick_last_x, g_mobile_stick_last_y, 0.0f);
            g_mobile_stick_active = 0;
        }
    }
}

"""
    input_c = replace_once(
        input_c,
        "/* ── Phase 3.1: Controller Arrival Event ────────────────────────── */\n",
        touch_code + "/* ── Phase 3.1: Controller Arrival Event ────────────────────────── */\n",
        "insert mobile touch transport",
    )

    input_c = replace_once(
        input_c,
        """    /* Log button transitions with timestamps for latency analysis */
    if (pad.Buttons != g_prev.Buttons) {
""",
        """    /* Mobile profile sends real touchscreen contacts to Sunshine/Android. */
    if (g_mapping.profile == BUTTON_MAPPING_PROFILE_MOBILE) {
        send_mobile_inputs(&pad);
        g_prev = pad;
        return;
    }

    /* Log button transitions with timestamps for latency analysis */
    if (pad.Buttons != g_prev.Buttons) {
""",
        "route mobile profile",
    )

    old_gamepad_build = """        uint16_t buttons = translate_buttons(pad.Buttons);
        int16_t lsx = map_analog(pad.Lx);
        int16_t lsy = -map_analog(pad.Ly);   /* invert Y */
        int16_t rsx, rsy;
        uint8_t lt, rt;

        /* Apply button mapper: L+combo → virtual L2/R2/right-stick/L3/R3 */
        apply_button_mapper_v2(pad.Buttons, &lsx, &lsy, &buttons, &lt, &rt, &rsx, &rsy);
"""
    new_gamepad_build = """        uint8_t lt = 0, rt = 0;
        uint16_t buttons;
        int16_t axis_x = map_analog(pad.Lx);
        int16_t axis_y = -map_analog(pad.Ly); /* Xbox positive Y is up */
        int16_t lsx = 0, lsy = 0, rsx = 0, rsy = 0;

        /* Keep the legacy combo helper referenced for old builds, but all
         * normal inputs now use the explicit per-button mapping table. */
        {
            uint16_t unused_flags = 0;
            int16_t unused_lsx = 0, unused_lsy = 0;
            int16_t unused_rsx = 0, unused_rsy = 0;
            uint8_t unused_lt = 0, unused_rt = 0;
            apply_button_mapper_v2(0, &unused_lsx, &unused_lsy, &unused_flags,
                                   &unused_lt, &unused_rt, &unused_rsx, &unused_rsy);
        }

        buttons = translate_buttons(pad.Buttons, &lt, &rt);
        if (g_mapping.xbox_stick_target == XBOX_STICK_LEFT) {
            lsx = axis_x;
            lsy = axis_y;
        } else if (g_mapping.xbox_stick_target == XBOX_STICK_RIGHT) {
            rsx = axis_x;
            rsy = axis_y;
        }
"""
    input_c = replace_once(input_c, old_gamepad_build, new_gamepad_build, "Xbox input packet mapping")

    # Reset touch-stick state whenever a new stream starts.
    input_c = replace_once(
        input_c,
        "    g_initialized = 1;\n    g_prev_valid = 0;\n",
        "    g_initialized = 1;\n    g_prev_valid = 0;\n    g_mobile_stick_active = 0;\n",
        "reset touch state on input init",
    )

    # The upstream Makefile globally force-includes limits.h via CFLAGS.
    # PSPSDK's default assembler rule inherits CFLAGS for preprocessed .S files,
    # so the assembler misreads C typedefs as opcodes. Keep the header for C/C++
    # but filter that one option out of assembler flags.
    makefile_path = root / "Makefile"
    makefile = makefile_path.read_text(encoding="utf-8")
    makefile = replace_once(
        makefile,
        "include $(PSPSDK)/lib/build.mak",
        "include $(PSPSDK)/lib/build.mak\n\n"
        "# PSPSDK appends CFLAGS to ASFLAGS above; strip the forced C header only after that.\n"
        "override ASFLAGS := $(filter-out -include limits.h,$(ASFLAGS))\n\n"
        "# psp-build-exports emits its own NULL macro; compile that generated file without forced limits.h.\n"
        "exports.o: exports.c\n"
        "\t$(CC) $(filter-out -include limits.h,$(CFLAGS)) -c -o $@ $<",
        "assembler-safe flags and generated exports compile",
    )

    # GCC 15 reports a known maybe-uninitialized false positive in Opus's
    # fixed-point autocorrelation path. Keep all other warnings fatal and
    # downgrade only this warning for the bundled codec compilation.
    makefile = replace_once(
        makefile,
        "OPUS_CFLAGS = -DOPUS_BUILD -include opus_psp_config.h",
        "OPUS_CFLAGS = -Wno-error=maybe-uninitialized -DOPUS_BUILD -include opus_psp_config.h",
        "Opus GCC 15 warning policy",
    )

    # The current PSPSDK intraFont API has a six-argument signature. This
    # upstream source revision still uses the older five-argument form.
    ui_manager_path = root / "src/ui_manager.cpp"
    ui_manager = ui_manager_path.read_text(encoding="utf-8")
    old_style_args = ", 0, INTRAFONT_ALIGN_"
    style_call_count = ui_manager.count(old_style_args)
    if style_call_count != 21:
        raise RuntimeError(
            f"intraFontSetStyle compatibility: expected 21 old-style calls, found {style_call_count}"
        )
    ui_manager = ui_manager.replace(
        old_style_args, ", 0, 0.0f, INTRAFONT_ALIGN_"
    )

    # GCC 15 warns that strncpy may truncate the server-provided game title,
    # and this repository builds with -Werror. Copy at most N-1 bytes manually.
    grid_path = root / "src/game_grid_ui.cpp"
    grid_ui = grid_path.read_text(encoding="utf-8")
    grid_ui = replace_once(
        grid_ui,
        "        strncpy(s_tiles[i].title, info->title, 63);",
        "        {\n"
        "            size_t title_len = 0;\n"
        "            while (title_len < sizeof(s_tiles[i].title) - 1 &&\n"
        "                   info->title[title_len] != '\\0') {\n"
        "                s_tiles[i].title[title_len] = info->title[title_len];\n"
        "                ++title_len;\n"
        "            }\n"
        "            s_tiles[i].title[title_len] = '\\0';\n"
        "        }",
        "bounded game-title copy",
    )

    # Current PSPSDK exposes CONNECTAP, DISPLAYSTATUS and CONNECT_ADHOC only.
    # Use the standard saved-access-point dialog instead of the unavailable
    # CONNECTAP_LASTUSED extension from the newer upstream source.
    netconf_path = root / "src/netconf_ui.c"
    netconf_ui = netconf_path.read_text(encoding="utf-8")
    # Keep Wi-Fi stage diagnostics available even in RETAIL_BUILD, where the
    # normal diag logger is compiled out. The file is small and append-only.
    netconf_diag_helper = """#include <pspiofilemgr.h>
#include <stdio.h>

static void netconf_diag_write(const char *tag, int value1, int value2)
{
    char line[160];
    int len;
    SceUID fd;
    sceIoMkdir("ms0:/PSP", 0777);
    sceIoMkdir("ms0:/PSP/SAVEDATA", 0777);
    sceIoMkdir("ms0:/PSP/SAVEDATA/Moonlight", 0777);
    len = snprintf(line, sizeof(line), "%s a=0x%08X b=%d\\n",
                   tag, (unsigned)value1, value2);
    if (len < 0) return;
    if (len >= (int)sizeof(line)) len = (int)sizeof(line) - 1;
    fd = sceIoOpen("ms0:/PSP/SAVEDATA/Moonlight/netconf_diag.txt",
                   PSP_O_WRONLY | PSP_O_CREAT | PSP_O_APPEND, 0777);
    if (fd >= 0) {
        (void)sceIoWrite(fd, line, (SceSize)len);
        sceIoClose(fd);
    }
}
"""
    netconf_ui = replace_once(
        netconf_ui,
        '#include "diag_log.h"\n',
        '#include "diag_log.h"\n' + netconf_diag_helper,
        "always-on Wi-Fi stage diagnostic writer",
    )
    netconf_ui = replace_once(
        netconf_ui,
        "    int apctl_inited = 0;\n",
        "    int apctl_inited = 0;\n"
        "    int last_logged_apctl_state = -1;\n",
        "track APCTL state transitions for diagnostics",
    )
    netconf_ui = replace_once(
        netconf_ui,
        '    diag_log_write("NET", "[NETCONF] start\\n");',
        '    netconf_diag_write("begin", (int)sceKernelDevkitVersion(), 0);\n'
        '    diag_log_write("NET", "[NETCONF] start\\n");',
        "record Wi-Fi setup entry",
    )
    netconf_ui = replace_once(
        netconf_ui,
        '    diag_log_write("NET", "[NETCONF] load COMMON ret=0x%08X\\n", (unsigned)ret);',
        '    diag_log_write("NET", "[NETCONF] load COMMON ret=0x%08X\\n", (unsigned)ret);\n'
        '    netconf_diag_write("load-common", ret, 0);',
        "record common net module load result",
    )
    netconf_ui = replace_once(
        netconf_ui,
        '    diag_log_write("NET", "[NETCONF] load INET ret=0x%08X\\n", (unsigned)ret);',
        '    diag_log_write("NET", "[NETCONF] load INET ret=0x%08X\\n", (unsigned)ret);\n'
        '    netconf_diag_write("load-inet", ret, 0);',
        "record inet net module load result",
    )
    netconf_ui = replace_once(
        netconf_ui,
        '    diag_log_write("NET", "[NETCONF] sceNetInit ret=0x%08X\\n", (unsigned)ret);',
        '    diag_log_write("NET", "[NETCONF] sceNetInit ret=0x%08X\\n", (unsigned)ret);\n'
        '    netconf_diag_write("net-init", ret, 0);',
        "record sceNetInit result",
    )
    netconf_ui = replace_once(
        netconf_ui,
        '    diag_log_write("NET", "[NETCONF] sceNetInetInit ret=0x%08X\\n", (unsigned)ret);',
        '    diag_log_write("NET", "[NETCONF] sceNetInetInit ret=0x%08X\\n", (unsigned)ret);\n'
        '    netconf_diag_write("inet-init", ret, 0);',
        "record sceNetInetInit result",
    )
    netconf_ui = replace_once(
        netconf_ui,
        '    diag_log_write("NET", "[NETCONF] sceNetApctlInit ret=0x%08X\\n", (unsigned)ret);',
        '    diag_log_write("NET", "[NETCONF] sceNetApctlInit ret=0x%08X\\n", (unsigned)ret);\n'
        '    netconf_diag_write("apctl-init", ret, 0);',
        "record sceNetApctlInit result",
    )
    netconf_ui = replace_once(
        netconf_ui,
        '    diag_log_write("NET", "[NETCONF] sceUtilityNetconfInitStart ret=0x%08X\\n",\n'
        '                   (unsigned)ret);',
        '    diag_log_write("NET", "[NETCONF] sceUtilityNetconfInitStart ret=0x%08X\\n",\n'
        '                   (unsigned)ret);\n'
        '    netconf_diag_write("utility-initstart", ret, 0);',
        "record Sony network utility launch result",
    )
    netconf_ui = replace_once(
        netconf_ui,
        "        if (status != prev_status) {\n",
        "        if (status != prev_status) {\n"
        '            netconf_diag_write("dialog-status", status, prev_status);\n',
        "record Sony network utility dialog status",
    )
    netconf_ui = replace_once(
        netconf_ui,
        '        diag_log_write("NET", "[NETCONF] post-dialog apctl ret=0x%08X state=%d\\n",\n'
        '                       (unsigned)ret, apctl_state);',
        '        diag_log_write("NET", "[NETCONF] post-dialog apctl ret=0x%08X state=%d\\n",\n'
        '                       (unsigned)ret, apctl_state);\n'
        '        netconf_diag_write("post-dialog-apctl", ret, apctl_state);',
        "record APCTL immediately after dialog",
    )
    netconf_ui = replace_once(
        netconf_ui,
        "            ret = sceNetApctlGetState(&apctl_state);\n"
        "            if (ret < 0) {",
        "            ret = sceNetApctlGetState(&apctl_state);\n"
        "            if (apctl_state != last_logged_apctl_state) {\n"
        '                netconf_diag_write("wait-apctl-state", ret, apctl_state);\n'
        "                last_logged_apctl_state = apctl_state;\n"
        "            }\n"
        "            if (ret < 0) {",
        "record asynchronous APCTL state changes",
    )
    netconf_ui = replace_once(
        netconf_ui,
        '                diag_log_write("NET", "[NETCONF] connected, IP acquired\\n");',
        '                diag_log_write("NET", "[NETCONF] connected, IP acquired\\n");\n'
        '                netconf_diag_write("connected-ip", ret, apctl_state);',
        "record successful Wi-Fi connection",
    )
    netconf_ui = replace_once(
        netconf_ui,
        "fail:\n",
        'fail:\n    netconf_diag_write("fail", ret, 0);\n',
        "record Wi-Fi setup failure code",
    )
    # Match the official PSPSDK netdialog sample's APCTL worker stack.
    netconf_ui = replace_once(
        netconf_ui,
        "sceNetApctlInit(0x2000, 42)",
        "sceNetApctlInit(0x8000, 48)",
        "use PSPSDK sample APCTL stack sizing",
    )
    netconf_ui = replace_once(
        netconf_ui,
        "netconf.action = PSP_NETCONF_ACTION_CONNECTAP_LASTUSED;",
        "netconf.action = PSP_NETCONF_ACTION_CONNECTAP;",
        "PSPSDK supported Wi-Fi dialog action",
    )
    # The XMB stores tested Wi-Fi connections as APCTL profiles. Prefer the
    # ordinary APCTL path (same as the PSPSDK network samples) before asking
    # the utility applet to show its setup UI; this avoids a silent applet
    # close on consoles that already have a saved profile.
    netconf_ui = replace_once(
        netconf_ui,
        "    pspUtilityNetconfData netconf;\n    int status;",
        "    pspUtilityNetconfData netconf;\n"
        "    struct pspUtilityNetconfAdhoc adhocparam;\n"
        "    int status;",
        "saved-profile netconf parameter storage",
    )
    # Do not call sceNetApctlConnect before launching the netconf utility.
    # The PSP utility owns connection selection and APCTL state transitions.
    # Starting it directly avoids racing its dialog against an APCTL disconnect.
    netconf_ui = replace_once(
        netconf_ui,
        "    memset(&netconf, 0, sizeof(netconf));\n    netconf.base.size",
        "    memset(&netconf, 0, sizeof(netconf));\n"
        "    memset(&adhocparam, 0, sizeof(adhocparam));\n"
        "    netconf.adhocparam = &adhocparam;\n"
        "    netconf.base.size",
        "initialize netconf auxiliary parameters",
    )
    # The utility can report NONE briefly while its dialog is being launched.
    # Match the PSPSDK netdialog sample: keep pumping until FINISHED rather
    # than mistaking the initial NONE state for a completed/cancelled dialog.
    netconf_ui = replace_once(
        netconf_ui,
        "        if (status == PSP_UTILITY_DIALOG_NONE) break;",
        "        if (status == PSP_UTILITY_DIALOG_FINISHED) break;",
        "wait for PSP netconf FINISHED state",
    )
    # A successful utility dialog can return while APCTL is still in
    # DISCONNECTED (state 0); the firmware performs the connect asynchronously.
    # Do not misclassify that transient state as the user cancelling. Follow
    # the PSPSDK network sample and wait for GOT_IP (state 4) with the existing
    # bounded timeout below.
    netconf_ui = replace_once(
        netconf_ui,
        "        if (apctl_state == 0) {\n"
        "            ret = -1; /* Cancelled */\n"
        "            goto fail;\n"
        "        }\n",
        "",
        "wait for APCTL state instead of treating state 0 as cancellation",
    )
    netconf_ui = replace_once(
        netconf_ui,
        '            ui_draw_spinner(180, 136, "Acquiring IP address...");',
        '            ui_draw_spinner(180, 136, "Waiting for Wi-Fi connection...");',
        "show connection wait after utility dialog",
    )

    # GCC 15 -Werror compatibility in upstream client/network helpers.
    identity_path = root / "src/client_identity.c"
    identity_c = identity_path.read_text(encoding="utf-8")
    identity_c = replace_once(
        identity_c,
        "    strncpy(out_uid, tmp, CLIENT_UID_LEN - 1);",
        "    memcpy(out_uid, tmp, CLIENT_UID_LEN - 1);",
        "bounded 16-character client UID copy",
    )

    control_path = root / "src/control_stream.c"
    control_c = control_path.read_text(encoding="utf-8")
    control_c = replace_once(
        control_c,
        "    hdr_peer = get_be16(data);\n    *out_sent_time = get_be16(data + 2);",
        "    hdr_peer = get_be16(data);\n    (void)hdr_peer; /* retained for protocol-header diagnostics */\n"
        "    *out_sent_time = get_be16(data + 2);",
        "unused protocol peer header value",
    )
    control_c = replace_once(
        control_c,
        "                                ctrl_log(\"[CTRL RX] TERMINATION type=0x%04X reason=0x%08X — setting me_running=0\\n\",\n"
        "                                         msg_type, reason);",
        "                                (void)reason; /* ctrl_log may compile out in retail mode */\n"
        "                                ctrl_log(\"[CTRL RX] TERMINATION type=0x%04X reason=0x%08X — setting me_running=0\\n\",\n"
        "                                         msg_type, reason);",
        "unused retail termination reason",
    )

    # The current PSPSDK exposes GetModuleIdByAddress, not GetModuleId.
    # Query the module owning a function address in each consumer module.
    session_path = root / "src/psp_avc_session.c"
    session_c = session_path.read_text(encoding="utf-8")
    session_c = replace_once(
        session_c,
        "AvcFixupModuleImports(sceKernelGetModuleId(),s->vsh_uid)",
        "AvcFixupModuleImports(sceKernelGetModuleIdByAddress((const void *)&psp_avc_session_open),s->vsh_uid)",
        "PSPSDK consumer module lookup in AVC session",
    )

    main_path = root / "src/main.c"
    main_c = main_path.read_text(encoding="utf-8")
    main_c = replace_once(
        main_c,
        'if (ret < 0) { halt_with_error("Wi-Fi", -1); return -1; }',
        'if (ret < 0) { halt_with_error("Wi-Fi", ret); return ret; }',
        "preserve the actual Wi-Fi setup error",
    )
    main_c = replace_once(
        main_c,
        "module_id = sceKernelGetModuleId();",
        "module_id = sceKernelGetModuleIdByAddress((const void *)&moonlight_main_shutdown_exit_callback_thread);",
        "PSPSDK module lookup in main shutdown",
    )

    # PSPSDK models SceInt32 as long on MIPS; use the SDK type for AVC
    # in/out status pointers instead of host-style int pointers.
    avc_session_header_path = root / "include/psp_avc_session.h"
    avc_session_header = avc_session_header_path.read_text(encoding="utf-8")
    avc_session_header = replace_once(
        avc_session_header,
        "    int decode_state;",
        "    SceInt32 decode_state;",
        "AVC decode state SDK integer width",
    )

    avc_submit_path = root / "src/psp_avc_submit.c"
    avc_submit = avc_submit_path.read_text(encoding="utf-8")
    avc_submit = replace_once(
        avc_submit,
        "    int r,count=0,w,h; Nal n; AvcStreamFormat format;",
        "    int r,w,h; SceInt32 count=0; Nal n; AvcStreamFormat format;",
        "AVC decode count SDK integer width",
    )
    avc_submit = replace_once(
        avc_submit,
        "    int r,count=0;",
        "    int r; SceInt32 count=0;",
        "AVC drain count SDK integer width",
    )

    # Fix retail GCC 15 warnings and one real AVC drain array overrun.
    avc_player_path = root / "src/psp_avc_player.c"
    avc_player_c = avc_player_path.read_text(encoding="utf-8")
    avc_player_c = replace_once(
        avc_player_c,
        "        for(i=0;i<AVC_FRAME_SLOTS;i++)\n            tail.rgba[i]=pixels+i*SLOT_BYTES;",
        "        for(i=0;i<3;i++)\n            tail.rgba[i]=pixels+i*SLOT_BYTES;",
        "AVC drain output array has exactly three entries",
    )

    main_path = root / "src/main.c"
    main_c = main_path.read_text(encoding="utf-8")
    main_c = replace_once(
        main_c,
        "    int wake_ret = 0;\n    int wait_ret = 0;",
        "    int wake_ret = 0;\n    int wait_ret = 0;",
        "callback thread shutdown locals",
    )
    main_c = replace_once(
        main_c,
        "    g_callback_thread_id = -1;\n    g_exit_callback_id = -1;",
        "    (void)wake_ret; /* diag_log_write is compiled out in retail builds */\n"
        "    g_callback_thread_id = -1;\n    g_exit_callback_id = -1;",
        "retail callback wake result use",
    )
    main_c = replace_once(
        main_c,
        "                       (unsigned)ret);\n    } else {\n        diag_log_write(\"MAIN\", \"process-exit no entry framebuffer snapshot",
        "                       (unsigned)ret);\n        (void)ret; /* diag_log_write is compiled out in retail builds */\n"
        "    } else {\n        diag_log_write(\"MAIN\", \"process-exit no entry framebuffer snapshot",
        "retail framebuffer restore result use",
    )
    main_c = replace_once(
        main_c,
        "    diag_log_flush();\n    r = psp_avc_player_open_profile(480, 272, NULL,",
        "    diag_log_flush();\n    (void)caller_priority; /* retained for non-retail diagnostics */\n"
        "    r = psp_avc_player_open_profile(480, 272, NULL,",
        "retail AVC entry priority use",
    )
    main_c = replace_once(
        main_c,
        "        u32 frame_decode_ts = 0;",
        "        unsigned int frame_decode_ts = 0;",
        "AVC player timestamp pointer type",
    )
    main_c = replace_once(
        main_c,
        "                                   hs.bw_usable_pct,hs.bw_video_packets_s);\n#endif\n#endif\n                }",
        "                                   hs.bw_usable_pct,hs.bw_video_packets_s);\n#endif\n#endif\n"
        "                    (void)hud_video_payload_kbps;\n"
        "                    (void)hud_video_fec_kbps;\n"
        "                    (void)hud_audio_payload_kbps;\n"
        "                    (void)hud_audio_fec_kbps;\n"
        "                }",
        "retail HUD bandwidth diagnostics-only locals",
    )

    # PSPSDK uses SceNetInetTimeval for sceNetInetSelect; newlib's
    # struct timeval has a 64-bit tv_sec and is not pointer-compatible.
    network_path = root / "src/network_connect.c"
    network_c = network_path.read_text(encoding="utf-8")
    tv_count = network_c.count("struct timeval tv;")
    timeout_count = network_c.count("struct timeval timeout;")
    if tv_count != 4 or timeout_count != 1:
        raise RuntimeError(
            f"sceNetInetSelect timeval anchors changed: tv={tv_count}, timeout={timeout_count}"
        )
    network_c = network_c.replace("struct timeval tv;", "SceNetInetTimeval tv;")
    network_c = network_c.replace("struct timeval timeout;", "SceNetInetTimeval timeout;")

    network_c = replace_once(
        network_c,
        "             (unsigned)rssi_ret,\n             rssi);\n}",
        "             (unsigned)rssi_ret,\n             rssi);\n"
        "    (void)ap_ret; (void)ip_ret; (void)rssi; /* logging may compile out */\n}",
        "retail TLS network state diagnostics",
    )
    network_c = replace_once(
        network_c,
        "             (unsigned)inet_ret, (unsigned)net_ret,\n"
        "             (unsigned)inet_unload_ret, (unsigned)common_unload_ret);\n"
        "    pspDebugScreenPrintf(\"wifi: disconnected\\n\");",
        "             (unsigned)inet_ret, (unsigned)net_ret,\n"
        "             (unsigned)inet_unload_ret, (unsigned)common_unload_ret);\n"
        "    (void)disconnect_ret; (void)resolver_ret; (void)apctl_ret;\n"
        "    (void)inet_ret; (void)net_ret; (void)inet_unload_ret;\n"
        "    (void)common_unload_ret; /* pair_log compiles out in retail mode */\n"
        "    pspDebugScreenPrintf(\"wifi: disconnected\\n\");",
        "retail Wi-Fi disconnect diagnostics",
    )

    # Finish GCC 15 retail diagnostics and bounded network string handling.
    network_me_path = root / "src/network_me.c"
    network_me_c = network_me_path.read_text(encoding="utf-8")
    network_me_c = replace_once(
        network_me_c,
        "    net_log(\"[PREPLAY PING] exiting seq=%u fails=%u\\n\", last_seq, fails);\n"
        "    sceKernelExitDeleteThread(0);",
        "    net_log(\"[PREPLAY PING] exiting seq=%u fails=%u\\n\", last_seq, fails);\n"
        "    (void)last_seq; /* net_log compiles out in retail mode */\n"
        "    sceKernelExitDeleteThread(0);",
        "retail preplay ping sequence diagnostic",
    )

    network_c = replace_once(
        network_c,
        "    char serverinfo_url[256];",
        "    char serverinfo_url[1100];",
        "server-info fallback URL capacity for path[1024]",
    )
    network_c = replace_once(
        network_c,
        "static int rtsp_describe(int sock, char *sdp_buf, int sdp_size)\n{\n"
        "    char request[512];",
        "static int rtsp_describe(int sock, char *sdp_buf, int sdp_size)\n{\n"
        "    char request[RTSP_BUF_SIZE];",
        "RTSP DESCRIBE request capacity",
    )
    network_c = replace_once(
        network_c,
        "    /* ---- Parse \"http://host:port/path\" ---------------------------------- */\n    {\n        const char *p = url;",
        "    if (!url || !resp || resp_size <= 0) return -1;\n\n"
        "    /* ---- Parse \"http://host:port/path\" ---------------------------------- */\n"
        "    {\n        const char *p = url;",
        "HTTP response output validation",
    )
    network_c = replace_once(
        network_c,
        "    body = strstr(raw, \"\\r\\n\\r\\n\");\n"
        "    if (body) {\n"
        "        body += 4;\n"
        "        strncpy(resp, body, resp_size - 1);\n"
        "    } else {\n"
        "        strncpy(resp, raw, resp_size - 1);\n"
        "    }\n"
        "    resp[resp_size - 1] = '\\0';",
        "    body = strstr(raw, \"\\r\\n\\r\\n\");\n"
        "    if (body) body += 4;\n"
        "    else body = raw;\n"
        "    {\n"
        "        size_t copy_len = strlen(body);\n"
        "        if (copy_len >= (size_t)resp_size) copy_len = (size_t)resp_size - 1;\n"
        "        memcpy(resp, body, copy_len);\n"
        "        resp[copy_len] = '\\0';\n"
        "    }",
        "bounded HTTP body copy",
    )

    # Variables whose only consumer is a compiled-out retail diagnostic.
    decoder_path = root / "src/decoder_thread.c"
    decoder_c = decoder_path.read_text(encoding="utf-8")
    decoder_c = replace_once(
        decoder_c,
        "                (unsigned)g_last_good_frame, (unsigned)s_live_trim_count);\n"
        "    }\n\n"
        "    g_packet_rb->tail = sof_idx;",
        "                (unsigned)g_last_good_frame, (unsigned)s_live_trim_count);\n"
        "    }\n"
        "    (void)dropped; /* dec_log compiles out in retail mode */\n\n"
        "    g_packet_rb->tail = sof_idx;",
        "retail live-trim dropped count",
    )
    decoder_c = replace_once(
        decoder_c,
        "                s_hw_reset_result_logs++;\n"
        "            }\n"
        "            if (reset_result < 0 || !ready_after) {",
        "                s_hw_reset_result_logs++;\n"
        "            }\n"
        "            (void)ready_before; /* dec_log compiles out in retail mode */\n"
        "            if (reset_result < 0 || !ready_after) {",
        "retail AVC reset ready-before value",
    )
    decoder_c = replace_once(
        decoder_c,
        "                        loop_count, g_frames_decoded, g_frames_dropped,\n"
        "                        (unsigned)queued);\n"
        "                last_heartbeat = now;",
        "                        loop_count, g_frames_decoded, g_frames_dropped,\n"
        "                        (unsigned)queued);\n"
        "                (void)queued; /* dec_log compiles out in retail mode */\n"
        "                last_heartbeat = now;",
        "retail decoder heartbeat queue count",
    )
    decoder_c = replace_once(
        decoder_c,
        "                dec_log(\"PPS parsed: pps_id=%u sps_id=%u entropy=%d pof=%d rbsp=%d\\n\",\n"
        "                        pps_id, sps_id, entropy_flag, pic_order_present_flag, rbsp_len);",
        "                dec_log(\"PPS parsed: pps_id=%u sps_id=%u entropy=%d pof=%d rbsp=%d\\n\",\n"
        "                        pps_id, sps_id, entropy_flag, pic_order_present_flag, rbsp_len);\n"
        "                (void)pic_order_present_flag; /* diagnostic-only PPS field */",
        "retail PPS picture-order diagnostic",
    )

    stream_resolution_path = root / "src/stream_resolution.c"
    stream_resolution_c = stream_resolution_path.read_text(encoding="utf-8")
    stream_resolution_c = replace_once(
        stream_resolution_c,
        "    old_step = g_res_scaler.current_step;",
        "    old_step = g_res_scaler.current_step;\n"
        "    (void)old_step; /* diag_log_write compiles out in retail mode */",
        "retail resolution scaler old step diagnostic",
    )

    upnp_path = root / "src/upnp_client.c"
    upnp_c = upnp_path.read_text(encoding="utf-8")
    upnp_c = replace_once(
        upnp_c,
        "        struct timeval tv;",
        "        SceNetInetTimeval tv;",
        "UPnP sceNetInetSelect timeout type",
    )

    upnp_c = replace_once(
        upnp_c,
        "static char s_control_url[256] = {0};",
        "static char s_control_url[512] = {0};",
        "UPnP control URL maximum origin plus path capacity",
    )
    upnp_c = replace_once(
        upnp_c,
        "    strncpy(out, info.ip, out_size - 1);\n    out[out_size - 1] = '\\0';",
        "    {\n"
        "        size_t ip_len = strlen(info.ip);\n"
        "        if (ip_len >= (size_t)out_size) ip_len = (size_t)out_size - 1;\n"
        "        memcpy(out, info.ip, ip_len);\n"
        "        out[ip_len] = '\\0';\n"
        "    }",
        "bounded local IPv4 copy",
    )

    # Remaining host-discovery SDK timeval and retail diagnostic warnings.
    host_discovery_path = root / "src/host_discovery.c"
    host_discovery_c = host_discovery_path.read_text(encoding="utf-8")
    host_tv_count = host_discovery_c.count("struct timeval tv;")
    if host_tv_count != 2:
        raise RuntimeError(f"host discovery select timeout anchors changed: {host_tv_count}")
    host_discovery_c = host_discovery_c.replace(
        "struct timeval tv;", "SceNetInetTimeval tv;"
    )
    host_discovery_c = replace_once(
        host_discovery_c,
        "         join_ret, join_ret < 0 ? sceNetInetGetErrno() : 0);\n"
        "    }",
        "         join_ret, join_ret < 0 ? sceNetInetGetErrno() : 0);\n"
        "        (void)join_ret; /* diag_log_write compiles out in retail mode */\n"
        "    }",
        "retail multicast join diagnostic result",
    )

    rtp_fec_path = root / "src/rtp_fec.c"
    rtp_fec_c = rtp_fec_path.read_text(encoding="utf-8")
    rtp_fec_c = replace_once(
        rtp_fec_c,
        "                       (slot < FEC_MAX_PACKETS) ? g_slots[slot].len : 0,\n"
        "                       nv_off, spi, frame, mf, fec_info);\n"
        "    }",
        "                       (slot < FEC_MAX_PACKETS) ? g_slots[slot].len : 0,\n"
        "                       nv_off, spi, frame, mf, fec_info);\n"
        "        (void)spi; (void)frame; (void)mf; (void)fec_info;\n"
        "    }",
        "retail FEC packet reject diagnostics",
    )

    config_path = root / "src/config.c"
    config_c = config_path.read_text(encoding="utf-8")
    config_c = replace_once(
        config_c,
        "        sprintf(line, \"manual_host_%d = %s,%s\\n\",\n"
        "                index,\n"
        "                g_manual_hosts[index].ip,\n"
        "                g_manual_hosts[index].mac);",
        "        snprintf(line, sizeof(line), \"manual_host_%d = %.15s,%.17s\\n\",\n"
        "                 index,\n"
        "                 g_manual_hosts[index].ip,\n"
        "                 g_manual_hosts[index].mac);",
        "bounded manual host config serialization",
    )

    power_path = root / "src/power_handler.c"
    power_c = power_path.read_text(encoding="utf-8")
    power_c = replace_once(
        power_c,
        "    struct timeval timeout;",
        "    SceNetInetTimeval timeout;",
        "power reconnect sceNetInetSelect timeout type",
    )

    audio_path = root / "src/audio_thread.c"
    audio_c = audio_path.read_text(encoding="utf-8")
    audio_c = replace_once(
        audio_c,
        "    int packet_diag_was_plc = 0;",
        "    int packet_diag_was_plc = 0;\n"
        "    (void)packet_dequeue_us;\n"
        "    (void)packet_diag_rtp_ts;\n"
        "    (void)packet_diag_seq;\n"
        "    (void)packet_diag_from_pending;\n"
        "    (void)packet_diag_was_plc; /* retail telemetry is compiled out */",
        "retail audio packet telemetry diagnostic locals",
    )
    audio_c = replace_once(
        audio_c,
        "                u32 detected_step = 0;",
        "                u32 detected_step = 0;\n"
        "                (void)detected_step; /* audio_log compiles out in retail mode */",
        "retail audio detected RTP step diagnostic",
    )

    h_path.write_text(header, encoding="utf-8")
    c_path.write_text(input_c, encoding="utf-8")
    ui_path.write_text(UI_SOURCE, encoding="utf-8")
    makefile_path.write_text(makefile, encoding="utf-8")
    ui_manager_path.write_text(ui_manager, encoding="utf-8")
    grid_path.write_text(grid_ui, encoding="utf-8")
    netconf_path.write_text(netconf_ui, encoding="utf-8")
    identity_path.write_text(identity_c, encoding="utf-8")
    control_path.write_text(control_c, encoding="utf-8")
    session_path.write_text(session_c, encoding="utf-8")
    main_path.write_text(main_c, encoding="utf-8")
    avc_session_header_path.write_text(avc_session_header, encoding="utf-8")
    avc_submit_path.write_text(avc_submit, encoding="utf-8")
    avc_player_path.write_text(avc_player_c, encoding="utf-8")
    network_path.write_text(network_c, encoding="utf-8")
    network_me_path.write_text(network_me_c, encoding="utf-8")
    decoder_path.write_text(decoder_c, encoding="utf-8")
    stream_resolution_path.write_text(stream_resolution_c, encoding="utf-8")
    upnp_path.write_text(upnp_c, encoding="utf-8")
    host_discovery_path.write_text(host_discovery_c, encoding="utf-8")
    rtp_fec_path.write_text(rtp_fec_c, encoding="utf-8")
    config_path.write_text(config_c, encoding="utf-8")
    power_path.write_text(power_c, encoding="utf-8")
    audio_path.write_text(audio_c, encoding="utf-8")
    main_path.write_text(main_c, encoding="utf-8")
    print("Applied v3 full Xbox/mobile input mapping patch and assembler flag fix.")
    return 0


UI_SOURCE = r'''/*
 * Full PSP input mapper for Moonlight-PSP.
 * Copyright (C) 2026
 * Distributed under the same GPL-3.0 license as Moonlight-PSP.
 */
#include <pspkernel.h>
#include <pspctrl.h>
#include <stdio.h>
#include <string.h>

extern "C" {
#include "ui_manager.h"
#include "input.h"
#include "diag_log.h"
extern volatile unsigned int g_remote_buttons;
}

#define SCREEN_W 480
#define SCREEN_H 272
#define ITEM_COUNT 14
#define VISIBLE_ROWS 5

static int s_selected = 0;
static ButtonMapping s_mapping;

static const uint32_t kXboxTargets[] = {
    XBOX_MAP_NONE, XBOX_MAP_A, XBOX_MAP_B, XBOX_MAP_X, XBOX_MAP_Y,
    XBOX_MAP_DPAD_UP, XBOX_MAP_DPAD_DOWN, XBOX_MAP_DPAD_LEFT, XBOX_MAP_DPAD_RIGHT,
    XBOX_MAP_LB, XBOX_MAP_RB, XBOX_MAP_LT, XBOX_MAP_RT,
    XBOX_MAP_L3, XBOX_MAP_R3, XBOX_MAP_START, XBOX_MAP_BACK, XBOX_MAP_GUIDE
};

static const char *kXboxLabels[] = {
    "Unassigned", "A", "B", "X", "Y",
    "D-Pad Up", "D-Pad Down", "D-Pad Left", "D-Pad Right",
    "LB", "RB", "LT", "RT", "L3", "R3", "Start", "Back", "Guide"
};

static const char *kInputNames[PSP_MAP_COUNT] = {
    "PSP Cross", "PSP Circle", "PSP Square", "PSP Triangle",
    "D-Pad Up", "D-Pad Down", "D-Pad Left", "D-Pad Right",
    "PSP L Trigger", "PSP R Trigger", "PSP Start", "PSP Select"
};

static void read_pad(SceCtrlData *pad)
{
    sceCtrlPeekBufferPositive(pad, 1);
    pad->Buttons |= g_remote_buttons;
    g_remote_buttons = 0;
}

static void wait_release(void)
{
    SceCtrlData pad;
    do {
        read_pad(&pad);
        sceKernelDelayThread(16667);
    } while (pad.Buttons != 0);
}

static void set_defaults(void)
{
    static const uint32_t xbox[PSP_MAP_COUNT] = {
        XBOX_MAP_A, XBOX_MAP_B, XBOX_MAP_X, XBOX_MAP_Y,
        XBOX_MAP_DPAD_UP, XBOX_MAP_DPAD_DOWN, XBOX_MAP_DPAD_LEFT,
        XBOX_MAP_DPAD_RIGHT, XBOX_MAP_LB, XBOX_MAP_RB,
        XBOX_MAP_START, XBOX_MAP_BACK
    };
    static const uint16_t tx[PSP_MAP_COUNT] = {
        840, 930, 750, 840, 250, 250, 150, 350, 100, 900, 500, 500
    };
    static const uint16_t ty[PSP_MAP_COUNT] = {
        760, 630, 630, 500, 430, 820, 625, 625, 150, 150, 930, 80
    };
    unsigned int i;
    memset(&s_mapping, 0, sizeof(s_mapping));
    s_mapping.version = BUTTON_MAPPING_VERSION;
    s_mapping.modifier_button = PSP_CTRL_LTRIGGER;
    s_mapping.right_stick_mode = RIGHT_STICK_MODE_BUTTONS;
    s_mapping.l2_button = PSP_CTRL_LEFT;
    s_mapping.r2_button = PSP_CTRL_RIGHT;
    s_mapping.rs_up_button = PSP_CTRL_TRIANGLE;
    s_mapping.rs_down_button = PSP_CTRL_CROSS;
    s_mapping.rs_left_button = PSP_CTRL_SQUARE;
    s_mapping.rs_right_button = PSP_CTRL_CIRCLE;
    s_mapping.l3_button = PSP_CTRL_DOWN;
    s_mapping.r3_button = PSP_CTRL_UP;
    s_mapping.profile = BUTTON_MAPPING_PROFILE_XBOX;
    s_mapping.xbox_stick_target = XBOX_STICK_LEFT;
    s_mapping.mobile_buttons_enabled = (1u << PSP_MAP_COUNT) - 1u;
    for (i = 0; i < PSP_MAP_COUNT; ++i) {
        s_mapping.xbox_button_map[i] = xbox[i];
        s_mapping.mobile_x[i] = tx[i];
        s_mapping.mobile_y[i] = ty[i];
    }
    s_mapping.mobile_stick_x = 210;
    s_mapping.mobile_stick_y = 690;
    s_mapping.mobile_stick_radius = 120;
}

static const char *target_label(uint32_t value)
{
    unsigned int i;
    for (i = 0; i < sizeof(kXboxTargets) / sizeof(kXboxTargets[0]); ++i) {
        if (kXboxTargets[i] == value) return kXboxLabels[i];
    }
    return "Unassigned";
}

static void cycle_target(int map_index, int direction)
{
    unsigned int i;
    unsigned int count = sizeof(kXboxTargets) / sizeof(kXboxTargets[0]);
    unsigned int current = 0;
    for (i = 0; i < count; ++i) {
        if (kXboxTargets[i] == s_mapping.xbox_button_map[map_index]) {
            current = i;
            break;
        }
    }
    current = (current + count + direction) % count;
    s_mapping.xbox_button_map[map_index] = kXboxTargets[current];
}

static void set_touch_position(int map_index)
{
    SceCtrlData pad, previous;
    int x, y;
    int is_stick = (map_index == PSP_MAP_COUNT);

    if (is_stick) {
        x = (int)s_mapping.mobile_stick_x * (SCREEN_W - 1) / 1000;
        y = (int)s_mapping.mobile_stick_y * (SCREEN_H - 1) / 1000;
    } else {
        x = (int)s_mapping.mobile_x[map_index] * (SCREEN_W - 1) / 1000;
        y = (int)s_mapping.mobile_y[map_index] * (SCREEN_H - 1) / 1000;
    }
    wait_release();
    read_pad(&previous);

    while (1) {
        int moved = 0;
        read_pad(&pad);
        if (pad.Buttons & PSP_CTRL_LEFT)  { x -= 3; moved = 1; }
        if (pad.Buttons & PSP_CTRL_RIGHT) { x += 3; moved = 1; }
        if (pad.Buttons & PSP_CTRL_UP)    { y -= 3; moved = 1; }
        if (pad.Buttons & PSP_CTRL_DOWN)  { y += 3; moved = 1; }

        {
            int ax = (int)pad.Lx - 128;
            int ay = (int)pad.Ly - 128;
            if (ax > 18 || ax < -18) { x += ax / 28; moved = 1; }
            if (ay > 18 || ay < -18) { y += ay / 28; moved = 1; }
        }
        if (x < 0) x = 0;
        if (x > SCREEN_W - 1) x = SCREEN_W - 1;
        if (y < 0) y = 0;
        if (y > SCREEN_H - 1) y = SCREEN_H - 1;

        if (pad.Buttons & PSP_CTRL_CIRCLE) break;
        if (pad.Buttons & PSP_CTRL_CROSS) {
            if (is_stick) {
                s_mapping.mobile_stick_x = (uint16_t)(x * 1000 / (SCREEN_W - 1));
                s_mapping.mobile_stick_y = (uint16_t)(y * 1000 / (SCREEN_H - 1));
            } else {
                s_mapping.mobile_x[map_index] = (uint16_t)(x * 1000 / (SCREEN_W - 1));
                s_mapping.mobile_y[map_index] = (uint16_t)(y * 1000 / (SCREEN_H - 1));
                s_mapping.mobile_buttons_enabled |= (1u << map_index);
            }
            break;
        }

        ui_begin_frame();
        ui_draw_gradient_bg(UI_COL_BG_TOP, UI_COL_BG_BOT);
        ui_draw_header(is_stick ? "Place Virtual Joystick" : "Place Touch Button");
        ui_draw_rect_rounded(28, 46, 424, 174, 10, UI_COL_PANEL);
        ui_draw_border(28, 46, 424, 174, 2, UI_COL_BORDER_FOC);
        ui_draw_text(42, 65, UI_COL_TEXT_DIM, "Choose where this PSP input touches the phone.");
        ui_draw_rect_rounded(x - 7, y - 7, 14, 14, 7, UI_COL_BORDER_FOC);
        ui_draw_rect_rounded(x - 2, y - 14, 4, 28, 2, 0xFFFFFFFF);
        ui_draw_rect_rounded(x - 14, y - 2, 28, 4, 2, 0xFFFFFFFF);
        {
            char pos[48];
            snprintf(pos, sizeof(pos), "X: %d   Y: %d", x, y);
            ui_draw_text(42, 205, UI_COL_TEXT, pos);
        }
        ui_draw_footer_hint("{X}: Save  {O}: Cancel  D-Pad/Nub: Move");
        ui_end_frame();

        if (moved) sceKernelDelayThread(12000);
        else sceKernelDelayThread(16667);
        previous = pad;
        (void)previous;
    }
    wait_release();
}

static void edit_stick_target(int direction)
{
    s_mapping.xbox_stick_target =
        (s_mapping.xbox_stick_target + 3u + (uint32_t)direction) % 3u;
}

static const char *item_value(int item, char *buffer, size_t buffer_size)
{
    if (item == 0) {
        return s_mapping.profile == BUTTON_MAPPING_PROFILE_MOBILE ? "Mobile Touch" : "Xbox Gamepad";
    }
    if (item >= 1 && item <= (int)PSP_MAP_COUNT) {
        int index = item - 1;
        if (s_mapping.profile == BUTTON_MAPPING_PROFILE_XBOX)
            return target_label(s_mapping.xbox_button_map[index]);
        if (!(s_mapping.mobile_buttons_enabled & (1u << index)))
            return "Disabled";
        snprintf(buffer, buffer_size, "Touch %u,%u",
                 (unsigned int)s_mapping.mobile_x[index],
                 (unsigned int)s_mapping.mobile_y[index]);
        return buffer;
    }
    if (s_mapping.profile == BUTTON_MAPPING_PROFILE_MOBILE) {
        if (s_mapping.mobile_stick_radius == 0) return "Disabled";
        snprintf(buffer, buffer_size, "Touch stick %u,%u",
                 (unsigned int)s_mapping.mobile_stick_x,
                 (unsigned int)s_mapping.mobile_stick_y);
        return buffer;
    }
    switch (s_mapping.xbox_stick_target) {
        case XBOX_STICK_LEFT: return "Xbox Left Stick";
        case XBOX_STICK_RIGHT: return "Xbox Right Stick";
        default: return "Disabled";
    }
}

static void draw_menu(void)
{
    int first = s_selected - (VISIBLE_ROWS - 1);
    int row;
    if (first < 0) first = 0;
    ui_begin_frame();
    ui_draw_gradient_bg(UI_COL_BG_TOP, UI_COL_BG_BOT);
    ui_set_scissor(0, 32, SCREEN_W, 212);

    for (row = 0; row < VISIBLE_ROWS; ++row) {
        int item = first + row;
        int y = 39 + row * 40;
        int focused;
        char value[48];
        if (item >= ITEM_COUNT) break;
        focused = (item == s_selected);
        ui_draw_rect_rounded(28, y, 424, 34, 9,
                             focused ? UI_COL_BORDER_FOC : UI_COL_BORDER);
        ui_draw_rect_rounded(30, y + 2, 420, 30, 8,
                             focused ? g_ui_sel_color : g_ui_card_color);
        if (item == 0)
            ui_draw_text(43, y + 22, focused ? UI_COL_TEXT_FOCUS : UI_COL_TEXT, "Output Profile");
        else if (item <= (int)PSP_MAP_COUNT)
            ui_draw_text(43, y + 22, focused ? UI_COL_TEXT_FOCUS : UI_COL_TEXT, kInputNames[item - 1]);
        else
            ui_draw_text(43, y + 22, focused ? UI_COL_TEXT_FOCUS : UI_COL_TEXT, "PSP Analog Nub");
        ui_draw_text_inline(285, y + 22,
                            focused ? UI_COL_TEXT_FOCUS : UI_COL_TEXT_DIM,
                            item_value(item, value, sizeof(value)));
    }

    ui_clear_scissor();
    ui_draw_header("Full Controller Mapping");
    {
        char progress[32];
        snprintf(progress, sizeof(progress), "%d / %d", s_selected + 1, ITEM_COUNT);
        ui_draw_text_right((float)(SCREEN_W - 18), 22.0f, UI_COL_TEXT_DIM, progress);
    }
    if (s_mapping.profile == BUTTON_MAPPING_PROFILE_MOBILE)
        ui_draw_footer_hint("{X}: Place  {SQ}: Disable  {O}: Save  {SE}: Defaults");
    else
        ui_draw_footer_hint("{X}: Change  {LF}/{RF}: Cycle  {O}: Save  {SE}: Defaults");
    ui_end_frame();
}

extern "C" void button_mapping_ui_run(void)
{
    SceCtrlData pad, prev;
    s_selected = 0;
    button_mapping_get(&s_mapping);
    wait_release();
    read_pad(&prev);

    while (1) {
        read_pad(&pad);
        uint32_t pressed = pad.Buttons & ~prev.Buttons;
        prev = pad;

        if (pressed & PSP_CTRL_UP) {
            if (s_selected > 0) --s_selected;
        }
        if (pressed & PSP_CTRL_DOWN) {
            if (s_selected < ITEM_COUNT - 1) ++s_selected;
        }

        if (s_selected == 0) {
            if (pressed & (PSP_CTRL_LEFT | PSP_CTRL_RIGHT | PSP_CTRL_CROSS)) {
                s_mapping.profile =
                    s_mapping.profile == BUTTON_MAPPING_PROFILE_XBOX
                        ? BUTTON_MAPPING_PROFILE_MOBILE : BUTTON_MAPPING_PROFILE_XBOX;
            }
        } else if (s_selected <= (int)PSP_MAP_COUNT) {
            int index = s_selected - 1;
            if (s_mapping.profile == BUTTON_MAPPING_PROFILE_XBOX) {
                if (pressed & PSP_CTRL_LEFT) cycle_target(index, -1);
                if (pressed & (PSP_CTRL_RIGHT | PSP_CTRL_CROSS)) cycle_target(index, 1);
                if (pressed & PSP_CTRL_SQUARE) s_mapping.xbox_button_map[index] = XBOX_MAP_NONE;
            } else {
                if (pressed & PSP_CTRL_CROSS) set_touch_position(index);
                if (pressed & PSP_CTRL_SQUARE)
                    s_mapping.mobile_buttons_enabled &= ~(1u << index);
            }
        } else {
            if (s_mapping.profile == BUTTON_MAPPING_PROFILE_XBOX) {
                if (pressed & PSP_CTRL_LEFT) edit_stick_target(-1);
                if (pressed & (PSP_CTRL_RIGHT | PSP_CTRL_CROSS)) edit_stick_target(1);
            } else {
                if (pressed & PSP_CTRL_CROSS) set_touch_position((int)PSP_MAP_COUNT);
                if (pressed & PSP_CTRL_SQUARE) s_mapping.mobile_stick_radius = 0;
            }
        }

        if (pressed & PSP_CTRL_SELECT) set_defaults();
        if (pressed & PSP_CTRL_CIRCLE) {
            button_mapping_set(&s_mapping);
            diag_log_write("MAPUI", "saved profile=%u stickTarget=%u",
                           (unsigned)s_mapping.profile,
                           (unsigned)s_mapping.xbox_stick_target);
            diag_log_flush();
            break;
        }

        draw_menu();
        sceKernelDelayThread(16667);
    }
}
'''

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"PATCH FAILED: {exc}", file=sys.stderr)
        raise
