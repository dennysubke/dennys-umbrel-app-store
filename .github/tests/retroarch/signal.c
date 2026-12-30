// Silent, no-content libretro test core. Persist a marker after 20 frames.
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
typedef void (*video_cb)(const void *,unsigned,unsigned,size_t);
static video_cb display;
struct info {const char *name,*version,*ext; bool path,block;};
struct av {unsigned w,h,mw,mh; float aspect; double fps,hz;};
unsigned retro_api_version(void){return 1;}
void retro_set_environment(bool (*cb)(unsigned,void*)){bool yes=true;cb(18,&yes);}
void retro_set_video_refresh(video_cb cb){display=cb;}
void retro_get_system_info(struct info *p){*p=(struct info){"Signal","1","bin",false,false};}
void retro_get_system_av_info(struct av *p){*p=(struct av){160,120,160,120,4.f/3,60,44100};}
bool retro_load_game(const void *p){return !p;}
void retro_run(void){
 static uint16_t pixels[120][160]; static int n;
 for(int y=0;y<120;y++) for(int x=0;x<160;x++) pixels[y][x]=((x+n)%32)*1024+y*4;
 display(pixels,160,120,320);
 if(++n==20){FILE *f=fopen("/config/signal.frames","a");if(f){fputs("+",f);fclose(f);}}
}
void retro_init(void){} void retro_deinit(void){} void retro_reset(void){}
void retro_unload_game(void){} unsigned retro_get_region(void){return 0;}
void retro_set_audio_sample(void (*cb)(int16_t,int16_t)){}
void retro_set_audio_sample_batch(size_t (*cb)(const int16_t*,size_t)){}
void retro_set_input_poll(void (*cb)(void)){}
void retro_set_input_state(int16_t (*cb)(unsigned,unsigned,unsigned,unsigned)){}
void retro_set_controller_port_device(unsigned a,unsigned b){}
size_t retro_serialize_size(void){return 0;}
bool retro_serialize(void*a,size_t b){return false;}
bool retro_unserialize(const void*a,size_t b){return false;}
void retro_cheat_reset(void){} void retro_cheat_set(unsigned a,bool b,const char*c){}
bool retro_load_game_special(unsigned a,const void*b,size_t c){return false;}
void *retro_get_memory_data(unsigned a){return NULL;}
size_t retro_get_memory_size(unsigned a){return 0;}
