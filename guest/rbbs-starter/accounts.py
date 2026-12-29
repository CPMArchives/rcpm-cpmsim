#!/usr/bin/env python3
"""RBBS 4.3 persona account seed and offline, non-destructive merge.

The # status is the native logon denial, not a password convention.
The seed intentionally has NO operator record: merge with a valid existing
RBBS 4.3 account database. Never install the two seed files directly.
"""
import argparse
import collections
import hashlib
import json
import re
import struct
from pathlib import Path

SIZE=128
MAGIC=b'RBBS43 READ2\0'
FILES=('USERS.CCC','READPOS.CCC')

def digest(data): return hashlib.sha256(data).hexdigest()

def records(data):
    if len(data)%SIZE: raise ValueError('Incomplete CP/M record')
    return [data[i:i+SIZE] for i in range(0,len(data),SIZE)]

def name_field(record,limit):
    name,sep,_=record[:limit].partition(b'\0')
    if not sep or not name or len(name)>29 or name!=name.upper() or name.startswith(b' ') or name.endswith(b' ') or any(c<32 or c==127 for c in name):
        raise ValueError('Invalid canonical account name')
    return name

def header(count):
    if not 0<=count<=32766: raise ValueError('Invalid USERS count')
    # Native sprintf("MAX REC: %3d", count), with a trailing NUL.
    return (f'MAX REC: {count:3d}'.encode()+b'\0').ljust(SIZE,b' ')

def read_users(data):
    rows=records(data)
    if not rows: raise ValueError('Missing USERS header')
    m=re.fullmatch(rb'MAX REC: +([0-9]+)',rows[0].split(b'\0',1)[0])
    if not m or int(m[1])!=len(rows)-1: raise ValueError('Invalid USERS header/count')
    result={}
    for r in rows[1:]:
        n=name_field(r,31)
        if n in result: raise ValueError('Duplicate USERS account')
        result[n]=r
    return result

def pos_header():
    rec=bytearray(SIZE);rec[:len(MAGIC)]=MAGIC;rec[16]=32;rec[17]=1
    return bytes(rec)

def read_pos(data):
    rows=records(data)
    if not rows or rows[0]!=pos_header(): raise ValueError('Not V43 READ2')
    result={}
    for r in rows[1:]:
        n=name_field(r,32)
        if r[30:32]!=b'\0\0' or r[:32]!=n.ljust(32,b'\0') or any(r[96:]) or max(struct.unpack_from('<32H',r,32))>32767:
            raise ValueError('Invalid READ2 row')
        if n in result: raise ValueError('Duplicate READPOS account')
        result[n]=r
    return result

def persona_record(name):
    rec=bytearray(b' '*SIZE)
    def fld(at,value,width):
        b=value+b'\0'
        if len(b)>width: raise ValueError('Account field too long')
        rec[at:at+len(b)]=b
    fld(0,name,31)
    fld(31,b'#',2) # LOGON.C refuses this status before password verification.
    fld(33,b'0',2);fld(35,b'0',2)
    fld(37,b'LOCKED',7) # marker, never usable while # remains set
    fld(44,b'NEVER',23);fld(67,b'FICTIONAL - NO LOGIN',30)
    for at in range(97,122,4):fld(at,b'000',4)
    return bytes(rec)

def persona_pos(name):
    return name.ljust(32,b'\0')+bytes(96)

def seed(output,authors):
    names=sorted({x.encode('ascii') for x in authors})
    if b'SYSOP' in names or not names: raise ValueError('Invalid persona roster')
    for n in names: name_field(n.ljust(31,b'\0'),31)
    output.mkdir()
    data={FILES[0]:header(len(names))+b''.join(persona_record(n) for n in names),
          FILES[1]:pos_header()+b''.join(persona_pos(n) for n in names)}
    for f,b in data.items(): (output/f).write_bytes(b)
    verify_seed(output,authors)
    return {'locked_accounts':len(names),'status':'#','last_login':'NEVER','read_positions':'all zero',
            'merge_required':True,'files':{f:{'bytes':len(b),'sha256':digest(b)} for f,b in data.items()}}

def verify_seed(path,authors):
    users=read_users((path/FILES[0]).read_bytes());pos=read_pos((path/FILES[1]).read_bytes())
    expected={x.encode('ascii') for x in authors}
    if set(users)!=expected or set(pos)!=expected: raise ValueError('Persona author/account mismatch')
    for n in expected:
        if users[n]!=persona_record(n) or pos[n]!=persona_pos(n): raise ValueError('Incorrect seed account')
    return len(users)

def merge(existing,seed_dir,output):
    existing_u=(existing/FILES[0]).read_bytes();existing_p=(existing/FILES[1]).read_bytes()
    users=read_users(existing_u);pos=read_pos(existing_p)
    if b'SYSOP' not in users or users[b'SYSOP'][31:33]!=b'!\0':
        raise ValueError('Existing database must contain its real SYSOP account')
    if not set(users)<=set(pos): raise ValueError('Missing existing READ2 rows')
    s=read_users((seed_dir/FILES[0]).read_bytes());sp=read_pos((seed_dir/FILES[1]).read_bytes())
    verify_seed(seed_dir,[n.decode('ascii') for n in s])
    # Refuse even stale READPOS names: never overwrite a real identity.
    clashes=(set(s)&(set(users)|set(pos)))
    if clashes: raise ValueError('Account name collision; no changes: '+', '.join(n.decode('ascii','replace') for n in sorted(clashes)))
    u=header(len(users)+len(s))+existing_u[128:]+b''.join(s.values())
    p=existing_p+b''.join(sp.values())
    ru=read_users(u);rp=read_pos(p)
    if any(ru[n]!=r for n,r in users.items()) or any(rp[n]!=r for n,r in pos.items()):
        raise ValueError('Existing records changed')
    output.mkdir()
    (output/FILES[0]).write_bytes(u);(output/FILES[1]).write_bytes(p)
    print(f'Merged {len(s)} locked personas with {len(users)} existing accounts; no existing account/position records changed.')
    print('CALLERS.CCC not read, created or changed. Output is a staging pair only.')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--existing',type=Path,required=True,help='Directory containing extracted V43 USERS.CCC and READPOS.CCC')
    parser.add_argument('--seed',type=Path,required=True,help='Directory ACCOUNT-SEED from archive')
    parser.add_argument('--output',type=Path,required=True,help='New directory for staged merged pair')
    args=parser.parse_args()
    try:merge(args.existing,args.seed,args.output)
    except (ValueError,OSError) as e:parser.exit(1,str(e)+'\n')
