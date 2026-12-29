/* Compile as a standalone test: substitute only the WinSock bind result. */
#define RCPM_WINDOWS_HOST_IMPLEMENTATION
#include "host.h"
static int bind_error;
static int WSAAPI probe_bind(SOCKET fd, const struct sockaddr *address, int length) {
    (void)fd; (void)address; (void)length;
    if (!bind_error) return 0;
    WSASetLastError(bind_error);
    return SOCKET_ERROR;
}
#define bind probe_bind
#include "host.c"
#undef bind

int main(void) {
    int fd = rcpm_socket(AF_INET, SOCK_STREAM, 0);
    if (fd < 0) return 1;
    const int errors[] = {WSAEACCES, WSAEADDRINUSE, WSAEINVAL};
    const int expected[] = {EADDRINUSE, EADDRINUSE, EIO};
    for (unsigned i = 0; i < sizeof(errors) / sizeof(errors[0]); i++) {
        bind_error = errors[i]; errno = 0;
        if (rcpm_bind(fd, NULL, 0) != -1 || errno != expected[i]) {
            fprintf(stderr, "Bind error %d: expected errno %d, got %d\n",
                    bind_error, expected[i], errno);
            return 1;
        }
    }
    bind_error = 0;
    if (rcpm_bind(fd, NULL, 0) != 0 || rcpm_close(fd) != 0) return 1;
    puts("BIND-ERROR-PROBES-PASS: unavailable endpoints and other errors");
    return 0;
}
