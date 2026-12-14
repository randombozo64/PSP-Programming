/*
 * Standalone PSP Netconf isolation test.
 * This deliberately excludes Moonlight, AVC, and the Media Engine helper.
 * It uses the same network-module order and netconf thread priorities as
 * Moonlight's current startup path, then reports the exact return code.
 */
#include <pspkernel.h>
#include <pspdebug.h>
#include <pspdisplay.h>
#include <pspctrl.h>
#include <pspgu.h>
#include <psputility.h>
#include <psputility_netmodules.h>
#include <psputility_netconf.h>
#include <pspnet.h>
#include <pspnet_inet.h>
#include <pspnet_apctl.h>
#include <pspsdk.h>
#include <string.h>
#include <stdio.h>

PSP_MODULE_INFO("Moonlight WiFi Test", 0, 1, 0);
PSP_MAIN_THREAD_ATTR(THREAD_ATTR_USER | THREAD_ATTR_VFPU);
PSP_MAIN_THREAD_STACK_SIZE_KB(64);

#define FRAME_W 480
#define FRAME_H 272
#define BUF_W 512
#define FRAME_BYTES (BUF_W * FRAME_H * 4)

static unsigned int __attribute__((aligned(16))) gu_list[16 * 1024 / 4];
static volatile int exit_requested = 0;
static int gu_initialized = 0;

static int exit_callback(int arg1, int arg2, void *common)
{
    (void)arg1;
    (void)arg2;
    (void)common;
    exit_requested = 1;
    return 0;
}

static int callback_thread(SceSize args, void *argp)
{
    int cbid;
    (void)args;
    (void)argp;
    cbid = sceKernelCreateCallback("WifiTestExit", exit_callback, NULL);
    if (cbid >= 0) sceKernelRegisterExitCallback(cbid);
    sceKernelSleepThreadCB();
    return 0;
}

static void setup_callbacks(void)
{
    SceUID thid = sceKernelCreateThread("WifiTestCallback", callback_thread,
                                        0x11, 0xFA0, PSP_THREAD_ATTR_USER, NULL);
    if (thid >= 0) sceKernelStartThread(thid, 0, NULL);
}

static void setup_gu(void)
{
    sceGuInit();
    sceGuStart(GU_DIRECT, gu_list);
    sceGuDrawBuffer(GU_PSM_8888, (void *)0, BUF_W);
    sceGuDispBuffer(FRAME_W, FRAME_H, (void *)FRAME_BYTES, BUF_W);
    sceGuDepthBuffer((void *)(FRAME_BYTES * 2), BUF_W);
    sceGuOffset(2048 - (FRAME_W / 2), 2048 - (FRAME_H / 2));
    sceGuViewport(2048, 2048, FRAME_W, FRAME_H);
    sceGuScissor(0, 0, FRAME_W, FRAME_H);
    sceGuEnable(GU_SCISSOR_TEST);
    sceGuFinish();
    sceGuSync(GU_SYNC_FINISH, GU_SYNC_WHAT_DONE);
    sceDisplayWaitVblankStart();
    sceGuDisplay(GU_TRUE);
    gu_initialized = 1;
}

static void pump_frame(void)
{
    sceGuStart(GU_DIRECT, gu_list);
    sceGuClearColor(0xFF101820);
    sceGuClear(GU_COLOR_BUFFER_BIT);
    sceGuFinish();
    sceGuSync(GU_SYNC_FINISH, GU_SYNC_WHAT_DONE);
    sceDisplayWaitVblankStart();
    sceGuSwapBuffers();
}

static int is_already_loaded(int ret)
{
    return ret == (int)0x80110802 || ret == (int)0x80110F01;
}

static void show_result(const char *stage, int code,
                        int common, int inet, int net, int apctl,
                        int utility_status, int apctl_state)
{
    SceCtrlData pad;
    int released = 0;
    if (gu_initialized) {
        sceGuTerm();
        gu_initialized = 0;
    }
    pspDebugScreenInit();
    pspDebugScreenSetTextColor(0xFFFFFFFF);
    pspDebugScreenPrintf("MOONLIGHT WI-FI ISOLATION TEST\n\n");
    pspDebugScreenPrintf("No Moonlight / AVC code was loaded.\n\n");
    pspDebugScreenPrintf("Failed stage: %s\n", stage);
    pspDebugScreenPrintf("Return code:  0x%08X\n\n", (unsigned int)code);
    pspDebugScreenPrintf("Load COMMON:  0x%08X\n", (unsigned int)common);
    pspDebugScreenPrintf("Load INET:    0x%08X\n", (unsigned int)inet);
    pspDebugScreenPrintf("sceNetInit:   0x%08X\n", (unsigned int)net);
    pspDebugScreenPrintf("Apctl init:   0x%08X\n", (unsigned int)apctl);
    pspDebugScreenPrintf("Dialog state: %d\n", utility_status);
    pspDebugScreenPrintf("APCTL state:  %d\n\n", apctl_state);
    pspDebugScreenPrintf("Write down the Failed stage and Return code.\n");
    pspDebugScreenPrintf("Release the launch button, then press a button to exit.\n");
    sceCtrlSetSamplingCycle(0);
    sceCtrlSetSamplingMode(PSP_CTRL_MODE_ANALOG);
    /* Do not treat the CROSS/CIRCLE used to launch the EBOOT as dismissal. */
    while (!exit_requested) {
        memset(&pad, 0, sizeof(pad));
        sceCtrlPeekBufferPositive(&pad, 1);
        if (!pad.Buttons) released = 1;
        else if (released) break;
        sceKernelDelayThread(50000);
    }
    sceKernelExitGame();
}

int main(void)
{
    int common = 0, inet = 0, net = 0, apctl = 0;
    int ret, utility_status = -1, apctl_state = -1;
    int stage_code = 0;
    const char *failed_stage = "none";
    pspUtilityNetconfData data;
    struct pspUtilityNetconfAdhoc adhocparam;
    SceUInt32 dialog_start;

    setup_callbacks();
    pspDebugScreenInit();
    sceCtrlSetSamplingCycle(0);
    sceCtrlSetSamplingMode(PSP_CTRL_MODE_ANALOG);

    common = sceUtilityLoadNetModule(PSP_NET_MODULE_COMMON);
    if (common < 0 && !is_already_loaded(common)) {
        failed_stage = "Load COMMON";
        stage_code = common;
        goto failed;
    }

    inet = sceUtilityLoadNetModule(PSP_NET_MODULE_INET);
    if (inet < 0 && !is_already_loaded(inet)) {
        failed_stage = "Load INET";
        stage_code = inet;
        goto failed;
    }

    net = sceNetInit(512 * 1024, 42, 4096, 42, 4096);
    if (net < 0 && net != (int)0x80410201) {
        failed_stage = "sceNetInit";
        stage_code = net;
        goto failed;
    }

    ret = sceNetInetInit();
    if (ret < 0 && ret != (int)0x80410701) {
        failed_stage = "sceNetInetInit";
        stage_code = ret;
        goto failed;
    }

    apctl = sceNetApctlInit(0x8000, 48);
    if (apctl < 0 && apctl != (int)0x80410B01) {
        failed_stage = "sceNetApctlInit";
        stage_code = apctl;
        goto failed;
    }

    memset(&data, 0, sizeof(data));
    memset(&adhocparam, 0, sizeof(adhocparam));
    data.base.size = sizeof(data);
    data.base.language = PSP_SYSTEMPARAM_LANGUAGE_ENGLISH;
    data.base.buttonSwap = PSP_UTILITY_ACCEPT_CROSS;
    data.base.graphicsThread = 40;
    data.base.accessThread = 40;
    data.base.fontThread = 40;
    data.base.soundThread = 40;
    data.action = PSP_NETCONF_ACTION_CONNECTAP;
    data.adhocparam = &adhocparam;

    setup_gu();
    ret = sceUtilityNetconfInitStart(&data);
    if (ret < 0) {
        failed_stage = "sceUtilityNetconfInitStart";
        stage_code = ret;
        goto failed;
    }

    /* Reaching this message means Sony's Wi-Fi utility launched correctly. */
    dialog_start = sceKernelGetSystemTimeLow();
    while (!exit_requested) {
        pump_frame();
        utility_status = sceUtilityNetconfGetStatus();

        if (utility_status < 0) {
            failed_stage = "sceUtilityNetconfGetStatus";
            stage_code = utility_status;
            goto failed;
        }
        if (utility_status == PSP_UTILITY_DIALOG_VISIBLE) {
            ret = sceUtilityNetconfUpdate(1);
            if (ret < 0) {
                failed_stage = "sceUtilityNetconfUpdate";
                stage_code = ret;
                goto failed;
            }
        } else if (utility_status == PSP_UTILITY_DIALOG_QUIT) {
            ret = sceUtilityNetconfShutdownStart();
            if (ret < 0) {
                failed_stage = "sceUtilityNetconfShutdownStart";
                stage_code = ret;
                goto failed;
            }
        } else if (utility_status == PSP_UTILITY_DIALOG_FINISHED) {
            break;
        }

        if ((sceKernelGetSystemTimeLow() - dialog_start) > 90000000u) {
            failed_stage = "Dialog timeout";
            stage_code = -3;
            goto failed;
        }
        sceKernelDelayThread(1000);
    }

    ret = sceNetApctlGetState(&apctl_state);
    if (ret < 0) {
        failed_stage = "sceNetApctlGetState";
        stage_code = ret;
        goto failed;
    }

    show_result("NONE (dialog opened)", 0, common, inet, net, apctl,
                utility_status, apctl_state);
    return 0;

failed:
    show_result(failed_stage, stage_code, common, inet, net, apctl,
                utility_status, apctl_state);
    return 0;
}
