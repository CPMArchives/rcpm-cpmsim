/* Shared by cpmsim and the patched tcpser caller listener. */
#ifndef RCPM_LISTENER_H
#define RCPM_LISTENER_H
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#ifdef __CYGWIN__
#include <windows.h>
#define RCPM_LISTENER_PID ((long)GetCurrentProcessId())
#else
#define RCPM_LISTENER_PID ((long)getpid())
#endif
/* Keep the successfully bound socket: never probe, close and rebind. */
static int rcpm_listen_port(int fd, struct sockaddr_in *address, int strict,
                            const char *status_path, int backlog)
{
    unsigned start = ntohs(address->sin_port), port;
    const char *reserved = getenv("RCPM_PRIVATE_PORT");
    unsigned private_port = reserved ? (unsigned)strtoul(reserved, NULL, 10) : 0;
    if (start < 1 || start > 65535 || (strict != 0 && strict != 1)) {
        errno = EINVAL; return -1;
    }
    for (port = start; port <= 65535 && port < start + 100; port++) {
        if (port == private_port) {
            if (strict) { errno = EADDRINUSE; return -1; }
            continue;
        }
        address->sin_port = htons((unsigned short)port);
        if (bind(fd, (struct sockaddr *)address, sizeof(*address)) == 0) break;
        if (strict || errno != EADDRINUSE) return -1;
    }
    if (port > 65535 || port >= start + 100) { errno = EADDRINUSE; return -1; }
    if (listen(fd, backlog) < 0) return -1;
    if (status_path && *status_path) {
        char temporary[4096]; FILE *file; int failed;
        if (snprintf(temporary, sizeof(temporary), "%s.new", status_path) >= (int)sizeof(temporary)) {
            errno = ENAMETOOLONG; return -1;
        }
        file = fopen(temporary, "w");
        if (!file) return -1;
        failed = fprintf(file, "%ld %u %s\n", RCPM_LISTENER_PID, port,
                         inet_ntoa(address->sin_addr)) < 0;
        if (fclose(file)) failed = 1;
        if (failed || rename(temporary, status_path)) { unlink(temporary); return -1; }
    }
    printf("RCP/M listening on %s:%u\n", inet_ntoa(address->sin_addr), port);
    fflush(stdout);
    return 0;
}
#endif
