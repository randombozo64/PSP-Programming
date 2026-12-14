TARGET = WIFI_TEST
OBJS = main.o

PSP_FW_VERSION = 660
BUILD_PRX = 1

CFLAGS = -O2 -G0 -Wall -Wextra
CXXFLAGS = $(CFLAGS) -fno-exceptions -fno-rtti
ASFLAGS = $(CFLAGS)

LIBDIR =
LDFLAGS =
LIBS = -lpspgu -lpspge -lpspdebug -lpspdisplay -lpspctrl -lpspsdk \
       -lpspnet -lpspnet_inet -lpspnet_apctl -lpsputility -lpspuser -lc

EXTRA_TARGETS = EBOOT.PBP
PSP_EBOOT_TITLE = Moonlight WiFi Isolation Test

PSPSDK = $(shell psp-config --pspsdk-path)
include $(PSPSDK)/lib/build.mak
