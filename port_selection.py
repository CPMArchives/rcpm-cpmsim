"""Bounded public listener selection; the successful socket remains owned."""
import errno
import socket


def bind_listener(listener, address, port, strict='NO', excluded=()):
    if strict not in ('YES', 'NO'):
        raise ValueError('STRICT_PORT must be YES or NO')
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        raise ValueError('PORT must be in 1..65535')
    for candidate in range(port, min(port + 100, 65536)):
        if candidate in excluded:
            if strict == 'YES':
                raise OSError(errno.EADDRINUSE, 'PORT conflicts with an internal modem endpoint')
            continue
        try:
            listener.bind((address, candidate))
        except OSError as error:
            if strict == 'YES' or error.errno != errno.EADDRINUSE:
                raise
        else:
            listener.listen(4)
            return listener.getsockname()[1]
    raise OSError(errno.EADDRINUSE, 'No free TCP port in the bounded range (at most 100 ports)')
