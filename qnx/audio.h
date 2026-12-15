#ifndef AXIA_AUDIO_H
#define AXIA_AUDIO_H

enum { BINS = 1200, HZ = 200 };  /* 6 s, intervalos de 5 ms */
typedef struct {
    unsigned char magic[4], rpm_lo, rpm_hi, mode, tenths;
    unsigned char peak[BINS], motion[BINS];
} Trace;

enum { INVALID, QUIET, CLIPPED, INCONCLUSIVE, PERIODIC, ENGINE_ORDER, TURN_CLICKS, MODULATION };
typedef struct {
    int finding, count, milli_hz, regular_pct, motion_pct;
} Result;

void analyze(const Trace *trace, Result *out);
#endif
