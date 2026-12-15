/* QNX 8.0: un análisis por mensaje, sin archivos ni audio crudo en el servicio. */
#include "audio.h"
#include <errno.h>
#include <stdio.h>
#include <stdint.h>
#include <sys/dispatch.h>
#include <sys/iomsg.h>
#include <sys/neutrino.h>
#include <sys/syspage.h>

#define CHANNEL "axia.audio"

int request(const Trace *t, Result *r) {
    int coid = name_open(CHANNEL, 0);
    if (coid < 0) { perror("name_open"); return -1; }
    int status = MsgSend(coid, t, sizeof *t, r, sizeof *r);
    if (status < 0) perror("MsgSend");
    name_close(coid);
    return status;
}

int serve(void) {
    name_attach_t *port = name_attach(NULL, CHANNEL, 0);
    if (!port) { perror("name_attach"); return 1; }
    union { struct _pulse pulse; unsigned short type; Trace trace; } msg;
    struct _msg_info info;
    for (;;) {
        rcvid_t id = MsgReceive(port->chid, &msg, sizeof msg, &info);
        if (id < 0) {
            if (errno == EINTR) continue;
            perror("MsgReceive");
            break;
        }
        if (!id) {
            if (msg.pulse.code == _PULSE_CODE_DISCONNECT) ConnectDetach(msg.pulse.scoid);
            continue;
        }
        if (info.msglen >= 2 && msg.type == _IO_CONNECT) {
            MsgReply(id, EOK, NULL, 0);
            continue;
        }
        if (info.msglen != sizeof(Trace) || info.srcmsglen != sizeof(Trace) ||
            info.dstmsglen < sizeof(Result)) {
            MsgError(id, EINVAL);
            continue;
        }
        Result r;
        uint64_t start = ClockCycles();
        analyze(&msg.trace, &r);
        uint64_t elapsed = ClockCycles() - start;
        if (r.finding == INVALID) MsgError(id, EINVAL);
        else MsgReply(id, EOK, &r, sizeof r);
        fprintf(stderr, "analysis_us=%.2f\n", 1e6 * elapsed / SYSPAGE_ENTRY(qtime)->cycles_per_sec);
    }
    name_detach(port, 0);
    return 1;
}
