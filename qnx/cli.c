#include "audio.h"
#include <stdio.h>

#ifdef __QNXNTO__
#include <string.h>
int serve(void);
int request(const Trace *, Result *);
#endif

int main(int argc, char **argv) {
#ifdef __QNXNTO__
    if (argc == 2 && !strcmp(argv[1], "--serve")) return serve();
    int client = argc == 2 && !strcmp(argv[1], "--send");
    if (argc != 1 && !client) return 2;
#else
    (void)argv;
    if (argc != 1) return 2;
#endif
    Trace t;
    Result r = {0};
    if (fread(&t, 1, sizeof t, stdin) != sizeof t || getchar() != EOF || ferror(stdin)) {
        fputs("Se requiere una traza AX01 de 2408 bytes.\n", stderr);
        return 2;
    }
#ifdef __QNXNTO__
    if (client) {
        if (request(&t, &r) != 0) return 1;
    } else
#endif
    analyze(&t, &r);
    if (r.finding < QUIET || r.finding > MODULATION) return 2;
    const char *labels[] = {"invalid", "quiet", "clipped", "inconclusive", "periodic",
                            "engine_order", "turn_clicks", "modulation"};
    printf("{\"finding\":\"%s\",\"count\":%d,\"hz\":%.3f,\"regular_pct\":%d,\"motion_pct\":",
           labels[r.finding], r.count, r.milli_hz / 1000.0, r.regular_pct);
    if (r.motion_pct < 0) printf("null");
    else printf("%d", r.motion_pct);
    puts("}");
    return 0;
}
