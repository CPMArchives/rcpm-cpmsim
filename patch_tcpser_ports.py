"""Patch only tcpser's public caller bind; internal IP232 endpoints stay exact."""
from pathlib import Path
import shutil


def patch(source):
    path = source / 'src/ip.c'
    text = path.read_text()
    marker = '  char *ip_addr = NULL;'
    if '#include "rcpm_listener.h"' in text:
        raise ValueError('tcpser port-selection patch is already applied')
    if text.count(marker) != 1:
        raise ValueError('Unrecognized tcpser listener implementation')
    text = text.replace('#include "ip.h"', '#include "ip.h"\n#include "rcpm_listener.h"')
    text = text.replace(marker, '  int rcpm_public = port == 6400;\n' + marker)
    marker = '    rc = bind(sSocket,'
    if text.count(marker) != 1:
        raise ValueError('Unrecognized tcpser bind implementation')
    text = text.replace(marker, """    if (rcpm_public && getenv("RCPM_PORT_SELECT")) {
      const char *strict = getenv("RCPM_STRICT_PORT");
      if (strict && strcmp(strict, "YES") && strcmp(strict, "NO")) {
        close(sSocket); errno = EINVAL; return -1;
      }
      if (rcpm_listen_port(sSocket, &serverName, strict && !strcmp(strict, "YES"),
                           getenv("RCPM_LISTEN_STATUS"), BACK_LOG) < 0) {
        perror("RCP/M caller listener (at most 100 ports)");
        close(sSocket); return -1;
      }
      return sSocket;
    }
""" + marker)
    path.write_text(text)
    shutil.copy2(Path(__file__).parent / 'emulator/rcpm_listener.h', source / 'src/rcpm_listener.h')
