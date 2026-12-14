# Moonlight PSP — Full Input Remap Build

This folder contains a patcher and a dedicated GitHub Actions build for the GPL-3.0
[Moonlight-PSP](https://github.com/k4idyn/Moonlight-PSP) client. The workflow checks
out the upstream source at the pinned revision, applies the local patch, and builds
a retail PSP package.

## Input profiles

Open **Settings → Button Mapping** on the PSP.

### Xbox Gamepad

Every digital PSP input has its own output selector:

- Cross, Circle, Square, Triangle
- D-pad Up, Down, Left, Right
- L trigger and R trigger
- Start and Select

Each can be assigned to A/B/X/Y, D-pad directions, LB/RB, LT/RT, L3/R3,
Start, Back, Guide, or Unassigned. The PSP analog nub can drive either the
Xbox left stick, the Xbox right stick, or neither. The default mapping follows
the usual PSP-to-Xbox layout.

### Mobile Touch

Each digital PSP input has a saved touchscreen point. The mapper lets you place
that point using the PSP D-pad or analog nub. Held buttons stay pressed, and
different buttons use different pointer IDs so simultaneous presses become
multi-touch contacts.

The PSP analog nub can become a virtual touchscreen joystick. Select **PSP
Analog Nub** and place its centre on the phone's on-screen joystick. The radius
is stored in the mapping; setting the mobile stick to Disabled stops that contact.

Both sets of mappings are stored in the same saved profile file. Changing the
active profile does not erase the other profile's assignments.

## Build from GitHub Actions

1. Open the repository's **Actions** tab.
2. Select **Build Moonlight PSP (remappable)**.
3. Choose **Run workflow** on branch `moonlight-full-input-remap`.
4. Download the `Moonlight-PSP-remappable` artifact from the completed run.

The artifact contains:
- `EBOOT.PBP`
- `moonlight_me_helper.prx`

Copy both to:

```text
ms0:/PSP/GAME/Moonlight/
    EBOOT.PBP
    moonlight_me_helper.prx
```

The helper PRX is required by this upstream v1.5 hardware-decoder build. Do not
copy only the EBOOT.

## Android host: Mirror + Shizuku

The phone app is [Android Display Mirror](https://github.com/jqssun/android-display-mirror).
It has a Sunshine server built in; a separate PC Sunshine installation is not
part of this phone-host setup.

1. Install **Mirror** and **Shizuku** on the Galaxy S25.
2. Start Shizuku using Wireless debugging (instructions below).
3. Open Mirror and grant its Shizuku permission when Android asks. Mirror uses
   privileged input injection for controller and touchscreen events.
4. Start Mirror's built-in Sunshine streaming server.
5. Put the PSP and phone on the same 2.4 GHz Wi-Fi network, then pair the PSP
   Moonlight client with the phone host.

### Start Shizuku on an unrooted Galaxy S25

Shizuku's Wireless debugging method works on Android 11 and later. The pairing
is normally a one-time step; Android requires the Shizuku service to be started
again after a phone reboot.

1. On the phone, open **Settings → About phone → Software information**.
2. Tap **Build number** seven times and confirm the lock-screen PIN if asked.
3. Return to Settings, open **Developer options**, and enable **USB debugging**.
4. Open **Wireless debugging** and turn it on.
5. Open Shizuku and tap **Pairing** under **Start via Wireless debugging**.
6. In Android's Wireless debugging page, tap **Pair device with pairing code**.
7. Enter the six-digit code from Android in the Shizuku pairing notification.
8. Return to Shizuku and tap **Start**. Confirm the status says Shizuku is running.
9. Open Mirror. Accept its Shizuku permission request.

After restarting the phone, turn Wireless debugging back on and tap **Start** in
Shizuku again. You do not normally need to repeat pairing unless Android has
forgotten the pairing.

Keep USB debugging and Developer options enabled while using Shizuku. On Samsung
One UI, menu wording may vary slightly by software version.

## Network notes

- PSP Wi-Fi is 2.4 GHz only. The phone may use 2.4 GHz or 5 GHz if both bands are
  bridged on the same LAN, but the simplest first test is to put both on 2.4 GHz.
- Disable guest-network/client isolation on the router.
- Start with Moonlight's Performance preset; increase resolution only after
  input latency and frame delivery are stable.

## Source and patching

Upstream source: `k4idyn/Moonlight-PSP`, pinned to commit
`e5c5a0e1d2bc1d075160252ac1b3a637db2c716f`.

The build patch modifies `include/input.h`, `src/input.c`, and
`src/button_mapping_ui.cpp`. It adds the input-profile data model, migration
from the old saved mapping formats, Xbox-output selection, and Sunshine
touchscreen packet output on the Moonlight touch input channel.

The upstream project is GPL-3.0. This folder contains the local patch/build
automation; the upstream project remains the source of the streaming client.
