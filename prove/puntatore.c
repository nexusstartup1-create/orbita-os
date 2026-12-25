/* puntatore: mouse virtuale per le prove della shell (protocollo zwlr_virtual_pointer_v1).
 * Resta acceso e legge comandi da stdin, uno per riga:
 *   vai X Y | giu | su | clic | destro | rotella N | aspetta MS                      */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <wayland-client.h>
#include "vp.h"
static struct zwlr_virtual_pointer_manager_v1 *mgr; static struct wl_seat *seat;
static void add(void *d, struct wl_registry *r, uint32_t n, const char *i, uint32_t v) {
    if (!strcmp(i, "zwlr_virtual_pointer_manager_v1")) mgr = wl_registry_bind(r, n, &zwlr_virtual_pointer_manager_v1_interface, 1);
    else if (!strcmp(i, "wl_seat")) seat = wl_registry_bind(r, n, &wl_seat_interface, 1);
}
static void del(void *d, struct wl_registry *r, uint32_t n) {}
static const struct wl_registry_listener L = { add, del };
static uint32_t now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1000 + t.tv_nsec / 1000000; }
int main(int c, char **v) {
    int W = c > 1 ? atoi(v[1]) : 1440, H = c > 2 ? atoi(v[2]) : 900;
    struct wl_display *d = wl_display_connect(NULL); if (!d) return 1;
    struct wl_registry *r = wl_display_get_registry(d); wl_registry_add_listener(r, &L, NULL); wl_display_roundtrip(d);
    if (!mgr) { fprintf(stderr, "niente mouse virtuale\n"); return 2; }
    struct zwlr_virtual_pointer_v1 *p = zwlr_virtual_pointer_manager_v1_create_virtual_pointer(mgr, seat);
    char b[128]; int x, y, n;
#define F() (zwlr_virtual_pointer_v1_frame(p), wl_display_roundtrip(d))
#define B(k, s) (zwlr_virtual_pointer_v1_button(p, now(), k, s), F())
    while (fgets(b, sizeof b, stdin)) {
        if (sscanf(b, "vai %d %d", &x, &y) == 2) { zwlr_virtual_pointer_v1_motion_absolute(p, now(), x, y, W, H); F(); }
        else if (!strncmp(b, "giu", 3)) B(0x110, 1);
        else if (!strncmp(b, "su", 2)) B(0x110, 0);
        else if (!strncmp(b, "clic", 4)) { B(0x110, 1); usleep(60000); B(0x110, 0); }
        else if (!strncmp(b, "destro", 6)) { B(0x111, 1); usleep(60000); B(0x111, 0); }
        else if (sscanf(b, "rotella %d", &n) == 1) { zwlr_virtual_pointer_v1_axis(p, now(), 0, wl_fixed_from_int(n * 15)); F(); }
        else if (sscanf(b, "aspetta %d", &n) == 1) usleep(n * 1000);
    }
    return 0;
}
