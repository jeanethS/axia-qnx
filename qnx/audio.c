#include "audio.h"

static int correlation(const short *x, int n, int lag) {
    int total = 0;
    for (int i = lag; i < n; i++) total += x[i] * x[i-lag];
    return total;
}

/* Quita el fondo local y exige repetición tanto al periodo como al doble. */
static int modulation(const unsigned char *peak, int n) {
    short x[BINS];
    int sum = 0;
    for (int i = 0; i < 21; i++) sum += peak[i];
    for (int i = 10; i < n-10; i++) {
        x[i-10] = peak[i] - sum / 21;
        if (i+11 < n) sum += peak[i+11] - peak[i-10];
    }
    n -= 20;
    int energy = correlation(x, n, 0);
    if (energy < n * 4) return 0;
    int best = 0, lag = 0;
    for (int k = 6; k <= 100; k++) {
        int score = correlation(x, n, k);
        if (score > best && score >= 0.30 * energy &&
            correlation(x, n, 2*k) >= 0.18 * energy) {
            best = score;
            lag = k;
        }
    }
    return lag ? HZ * 1000 / lag : 0;
}

#ifdef __wasm__
static unsigned short positions[BINS / 6 + 1];
const unsigned short *peaks(void) { return positions; }
#endif

void analyze(const Trace *t, Result *r) {
    *r = (Result){.finding = INVALID, .motion_pct = -1};
    int rpm = t->rpm_lo + 256 * t->rpm_hi;
    int bins = t->tenths ? t->tenths * (HZ / 10) : BINS;
    if (t->magic[0] != 'A' || t->magic[1] != 'X' || t->magic[2] != '0' ||
        t->magic[3] != '1' || t->mode > 2 || bins < 4 * HZ || bins > BINS || rpm > 12000 ||
        (rpm && rpm < 300)) return;

    int sum = 0, saturated = 0, maximum = 0;
    for (int i = 0; i < bins; i++) {
        int a = t->peak[i];
        sum += a;
        saturated += a >= 254;
        if (a > maximum) maximum = a;
    }
    if (maximum < 5) { r->finding = QUIET; return; }
    if (saturated >= bins / 50) { r->finding = CLIPPED; return; }

    /* Un solo ataque por golpe, incluso si el eco rebasa el umbral. */
    int threshold = 3 * sum / bins + 4;
    int last = -BINS, first = -1, gaps[BINS / 6 + 1], observed = 0, hits = 0;
    for (int i = 1; i < bins; i++) {
        if (t->peak[i] < threshold || t->peak[i-1] >= threshold || i - last < 6) continue;
        if (first < 0) first = i;
        else gaps[r->count-1] = i - last;
        last = i;
#ifdef __wasm__
        positions[r->count] = i;
#endif
        r->count++;
        int motion = -1;
        for (int j = i-4; j <= i+4; j++)
            if (j >= 0 && j < bins && t->motion[j] != 255 && t->motion[j] > motion)
                motion = t->motion[j];
        observed += motion >= 0;
        hits += motion >= 15;
    }
    if (observed >= 4 && observed * 5 >= r->count * 4)
        r->motion_pct = hits * 100 / observed;
    int n = r->count - 1, span = last - first, regular = 0;
    if (n >= 5 && span >= HZ * 3) {
        for (int i = 0; i < n; i++) {
            int delta = gaps[i] * n - span;
            if (delta * 5 >= -span && delta * 5 <= span) regular++;
        }
        r->regular_pct = 100 * regular / n;
    }
    if (r->regular_pct < 75) {
        r->milli_hz = modulation(t->peak, bins);
        r->finding = r->milli_hz ? MODULATION : INCONCLUSIVE;
        return;
    }
    r->milli_hz = 1000 * HZ * n / span;
    r->finding = PERIODIC;
    /* Coincidencia de frecuencia en un solo régimen. No demuestra causalidad. */
    if (t->mode == 1 && rpm && r->milli_hz * 60 >= 900 * rpm &&
        r->milli_hz * 60 <= 1100 * rpm) r->finding = ENGINE_ORDER;
    if (t->mode == 2 && r->milli_hz <= 8000) r->finding = TURN_CLICKS;
}

#ifdef __wasm__
static Trace input;
static Result output;
Trace *buffer(void) { return &input; }
Result *inspect(void) { analyze(&input, &output); return &output; }
#endif
