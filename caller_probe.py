"""Bounded HELP transaction for legacy listings and interactive HELPC menus."""
import socket
import time

PROMPT = b'A0:SYSTEM>'


def read_until(caller, markers, deadline):
    reply=bytearray()
    caller.settimeout(.25)
    while not any(marker in reply for marker in markers):
        if time.monotonic()>=deadline:raise RuntimeError('Caller HELP probe timed out')
        try:part=caller.recv(16384)
        except socket.timeout:continue
        if not part:raise RuntimeError('Caller HELP probe disconnected')
        reply.extend(part)
        if len(reply)>65536:raise RuntimeError('Caller HELP probe exceeded response limit')
    return bytes(reply)


def probe_help(caller, deadline):
    for byte in b'HELP\r':
        caller.sendall(bytes([byte]));time.sleep(.03)
    reply=read_until(caller,(PROMPT,b'Enter Selection'),deadline)
    if b'Enter Selection' in reply and PROMPT not in reply:
        caller.sendall(b'\x03')
        reply+=read_until(caller,(PROMPT,),deadline)
    if len(reply)<100 or b'HELP?' in reply:
        raise RuntimeError('Caller HELP probe did not return help')
    return reply
