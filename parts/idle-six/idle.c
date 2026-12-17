#include <wayland-client.h>
#include "idle.h"
#include <sys/timerfd.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <stdint.h>
#include <time.h>
static struct wl_seat *seat;
static struct ext_idle_notifier_v1 *notifier;
static int version, dry, fired, idle, timer;
static int64_t last, limit=21600000;
static int64_t ms(clockid_t clock){
 struct timespec t;
 clock_gettime(clock,&t);
 return t.tv_sec*1000LL+t.tv_nsec/1000000;
}
static int64_t now(void){return ms(CLOCK_BOOTTIME);}
static void check(void){
 if (!fired && now()-last>=limit){
  if(dry){puts("test deadline reached");exit(0);}
  if(system("/usr/bin/timeout 5 /usr/bin/omarchy-shell lock lock | /usr/bin/grep -qx ok")==0 ||
     system("/usr/bin/timeout 5 /usr/bin/omarchy-shell lock status | /usr/bin/jq -e '.secure or .requested' >/dev/null")==0)
   fired=1;
 }
}
static void stopped(void *a,struct ext_idle_notification_v1 *b){
 if(!idle){idle=1; if(last>now()-2000)last=now()-2000;}
}
static void resumed(void *a,struct ext_idle_notification_v1 *b){
 check(); idle=0; last=now(); fired=0;
}
static const struct ext_idle_notification_v1_listener listener={stopped,resumed};
static void found(void *p,struct wl_registry *r,uint32_t n,const char *s,uint32_t v){
 if(!seat&&!strcmp(s,"wl_seat"))seat=wl_registry_bind(r,n,&wl_seat_interface,1);
 if(!strcmp(s,"ext_idle_notifier_v1")){
  version=v>=2?2:1;
  notifier=wl_registry_bind(r,n,&ext_idle_notifier_v1_interface,version);
 }
}
static void removed(void *p,struct wl_registry *r,uint32_t n){}
static const struct wl_registry_listener globals={found,removed};
int main(int argc,char **argv){
 dry=argc==2&&!strcmp(argv[1],"--test");
 if(dry)limit=5000;
 struct wl_display *d=wl_display_connect(NULL);
 if(!d)return 1;
 wl_registry_add_listener(wl_display_get_registry(d),&globals,NULL);
 if(wl_display_roundtrip(d)<0||!seat||!notifier)return 2;
 last=now();
 struct ext_idle_notification_v1 *obj=version==2?
 ext_idle_notifier_v1_get_input_idle_notification(notifier,2000,seat):
 ext_idle_notifier_v1_get_idle_notification(notifier,2000,seat);
 ext_idle_notification_v1_add_listener(obj,&listener,NULL);
 timer=timerfd_create(CLOCK_BOOTTIME,TFD_CLOEXEC);
 if(timer<0)return 3;
 struct pollfd f[]={{wl_display_get_fd(d),POLLIN,0},{timer,POLLIN,0}};
 fprintf(stderr,"idle protocol v%d, timeout %lld ms\n",version,(long long)limit);
 for(;;){
  check();
  // Do not refresh the activity stamp until Wayland has had time to
  // report inactivity if suspend began just before the 2s threshold.
  static int64_t prev_gap, hold_until;
  int64_t mono=ms(CLOCK_MONOTONIC), gap=now()-mono;
  if(gap-prev_gap>100)hold_until=mono+2500;
  prev_gap=gap;
  if(!idle && mono>=hold_until)last=now();
  int64_t wait=idle&&!fired?last+limit-now():2000;
  if(wait<1)wait=2000;
  if(fired)wait=60000;
  struct itimerspec t={.it_value={wait/1000,wait%1000*1000000}};
  if(timerfd_settime(timer,0,&t,NULL)<0||wl_display_flush(d)<0)return 4;
  if(poll(f,2,-1)<0)return 5;
  check();
  if(f[1].revents){uint64_t n;if(read(timer,&n,sizeof n)!=sizeof n)return 6;}
  if(f[0].revents&&wl_display_dispatch(d)<0)return 7;
 }
}
