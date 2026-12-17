#include <wayland-client.h>
#include "idle.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static struct wl_seat *seat;
static struct ext_idle_notifier_v1 *notifier;
static int test, blank;

static void found(void *p, struct wl_registry *r, uint32_t n, const char *s, uint32_t v) {
    if (!seat && !strcmp(s,"wl_seat"))
        seat=wl_registry_bind(r,n,&wl_seat_interface,1);
    if (!strcmp(s,"ext_idle_notifier_v1"))
        notifier=wl_registry_bind(r,n,&ext_idle_notifier_v1_interface,1);
}
static void removed(void *p, struct wl_registry *r, uint32_t n) {}
static const struct wl_registry_listener globals={found,removed};

static void stopped(void *sleep, struct ext_idle_notification_v1 *obj) {
    if (test) {
        if (sleep) { puts("suspend"); exit(blank ? 0 : 1); }
        puts("screen off");
        blank=1;
        return;
    }
    if (system("omarchy-shell idle status | jq -e '.enabled and (.stayAwake|not) and (.appInhibitors|length==0)' >/dev/null")!=0)
        return;
    if (sleep)
        system("grep -qx 1 /sys/class/power_supply/ACAD/online || systemctl suspend");
    else
        blank=system("hyprctl monitors -j | jq -e 'all(.[]; .dpmsStatus)' >/dev/null && hyprctl dispatch 'hl.dsp.dpms()'")==0;
}
static void resumed(void *sleep, struct ext_idle_notification_v1 *obj) {
    if (!sleep && blank && !test)
        system("hyprctl monitors -j | jq -e 'all(.[]; .dpmsStatus==false)' >/dev/null && hyprctl dispatch 'hl.dsp.dpms()'");
    blank=0;
}
static const struct ext_idle_notification_v1_listener listener={stopped,resumed};

int main(int argc, char **argv) {
    test=argc==2 && !strcmp(argv[1],"--test");
    struct wl_display *d=wl_display_connect(NULL);
    if (!d) return 1;
    wl_registry_add_listener(wl_display_get_registry(d),&globals,NULL);
    if (wl_display_roundtrip(d)<0 || !seat || !notifier) return 2;
    ext_idle_notification_v1_add_listener(ext_idle_notifier_v1_get_idle_notification(
        notifier,test?1000:180000,seat),&listener,NULL);
    ext_idle_notification_v1_add_listener(ext_idle_notifier_v1_get_idle_notification(
        notifier,test?3000:900000,seat),&listener,seat);
    while (wl_display_dispatch(d)>=0) {}
    return 3;
}
