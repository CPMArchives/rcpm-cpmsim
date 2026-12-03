static int win_listener_alive(long pid) {
    DWORD code; HANDLE process = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, (DWORD)pid);
    if (!process) return 0;
    int alive = GetExitCodeProcess(process, &code) && code == STILL_ACTIVE;
    CloseHandle(process); return alive;
}
static int listening_status(void) {
    int lease = open(".console.lock", O_RDWR);
    if (lease >= 0) { close(lease); puts("RCP/M is stopped."); return 1; }
    long pid; unsigned port; char address[64];
    FILE *file = fopen("state/listening-port", "r");
    if (!file) { puts("No active listening port recorded."); return 1; }
    int valid = fscanf(file, "%ld %u %63s", &pid, &port, address) == 3;
    fclose(file);
    if (!valid || pid <= 0 || port < 1 || port > 65535 || !(win_listener_alive(pid))) {
        puts("No active listening port recorded."); return 1;
    }
    printf("RCP/M listening address: %s:%u (listener PID %ld)\n", address, port, pid);
    return 0;
}
/* Windows foreground modem ownership; the add-on is not involved. */
static int launch_guest(char *const guest[], int owned_modem,
                        const char *address, const char *port, int lease) {
    (void)lease;
    if (!owned_modem) return win_process(guest, 1);
    WSADATA ws;
    if (WSAStartup(MAKEWORD(2, 2), &ws)) fail("Cannot initialize virtual modem sockets");
    SOCKET reservation = INVALID_SOCKET;
    unsigned first = (unsigned)strtoul(port, NULL, 10);
    struct sockaddr_in endpoint; memset(&endpoint, 0, sizeof(endpoint));
    endpoint.sin_family = AF_INET; endpoint.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    for (int attempt = 0; attempt < 128; attempt++) {
        reservation = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
        endpoint.sin_port = 0;
        int size = sizeof(endpoint);
        if (reservation == INVALID_SOCKET || bind(reservation, (struct sockaddr *)&endpoint, size) ||
            getsockname(reservation, (struct sockaddr *)&endpoint, &size)) fail("Cannot select private modem port");
        unsigned selected = ntohs(endpoint.sin_port);
        if (selected < first || selected >= first + 100) break;
        closesocket(reservation); reservation = INVALID_SOCKET;
    }
    if (reservation == INVALID_SOCKET) fail("Cannot select a private modem endpoint outside the caller range");
    char serial[40], callers[96], internal_port[16];
    snprintf(internal_port, sizeof(internal_port), "%u", ntohs(endpoint.sin_port));
    snprintf(serial, sizeof(serial), "127.0.0.1:%s", internal_port);
    snprintf(callers, sizeof(callers), "%s:%s", address, port);
    closesocket(reservation); WSACleanup();
    char *args[] = {"runtime/tcpser.exe", "-v", serial, "-p", callers, "-s", "2400",
                   "-S", "2400", "-i", "e0v1&c1&d2", "-l", "0", NULL};
    if (win_setenv("RCPM_PORT_SELECT", "1", 1) || win_setenv("RCPM_PRIVATE_PORT", internal_port, 1)) fail("Cannot configure port selection");
    wchar_t command[32768]; size_t used = 0;
    for (size_t k = 0; args[k]; k++) {
        wchar_t *value = win_wide(args[k]); win_argument(command, &used, value); free(value);
    }
    HANDLE job = CreateJobObjectW(NULL, NULL);
    JOBOBJECT_EXTENDED_LIMIT_INFORMATION limits; memset(&limits, 0, sizeof(limits));
    limits.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
    if (!job || !SetInformationJobObject(job, JobObjectExtendedLimitInformation, &limits, sizeof(limits)))
        fail("Cannot contain bundled modem");
    STARTUPINFOW startup; PROCESS_INFORMATION process;
    memset(&startup, 0, sizeof(startup)); startup.cb = sizeof(startup);
    if (!CreateProcessW(L"runtime\\tcpser.exe", command, NULL, NULL, FALSE,
                        CREATE_SUSPENDED | CREATE_NO_WINDOW, NULL, NULL, &startup, &process)) {
        CloseHandle(job); fail("Cannot start bundled runtime/tcpser.exe");
    }
    if (!AssignProcessToJobObject(job, process.hProcess) || ResumeThread(process.hThread) == (DWORD)-1) {
        TerminateProcess(process.hProcess, 1); CloseHandle(process.hThread);
        CloseHandle(process.hProcess); CloseHandle(job); fail("Cannot start contained modem");
    }
    CloseHandle(process.hThread);
    if (WaitForSingleObject(process.hProcess, 100) != WAIT_TIMEOUT) {
        CloseHandle(process.hProcess); CloseHandle(job); fail("Bundled modem exited during startup");
    }
    if (win_setenv("RCPM_MODEM_HOST", "127.0.0.1", 1) ||
        win_setenv("RCPM_MODEM_PORT", internal_port, 1)) {
        CloseHandle(process.hProcess); CloseHandle(job); fail("Cannot configure modem endpoint");
    }
    int ready = 0;
    for (int attempt = 0; attempt < 100; attempt++) {
        if (WaitForSingleObject(process.hProcess, 100) != WAIT_TIMEOUT) break;
        FILE *state = fopen("state/listening-port", "r");
        if (state) { fclose(state); ready = 1; break; }
    }
    if (!ready) { CloseHandle(process.hProcess); CloseHandle(job); fail("Modem did not report its listener; inspect state/tcpser.log and rebuild bundled tcpser"); }
    listening_status(); fflush(NULL);
    int code = win_process(guest, 1);
    CloseHandle(process.hProcess); CloseHandle(job);
    return code;
}
