#!/usr/bin/env python3
"""Small independent starter discussion for HUMONGOUS RCP/M 1.2.5."""
import collections,datetime as dt,hashlib,json,shutil,sys,textwrap
from pathlib import Path
from accounts import seed,verify_seed
HERE=Path(__file__).resolve().parent
N={
 'J':'JUNE NEWBYTE', 'P':'PAT DISKRAT', 'M':'MARTIN Z80DOC',
 'H':'MIKE S100MIKE','F':'FRANK OLDSYSOP','S':'SUE BOARDWALK',
 'R':'RUTH PAPERTRAIL','L':'LENA CLEARTXT','B':'SAM BITSMITH'}
# Each conversation is independently written, not taken from the hosted archive.
THREADS=[
 ('GENERAL','First evening on CP/M',[
 ('J','I came here after getting an emulator going. I know DIR and TYPE. What was the first useful thing you did with CP/M?'),
 ('F','Wrote a letter. The computer did not need to be very exciting after that. Being able to fix the spelling without starting over was exciting enough.'),
 ('L','My first useful job was a list of books. Plain text still has the nice property that nearly everything can read it.'),
 ('S','Welcome, June. Start with one little project you actually want to finish. The commands will stick better that way.'),
 ('J','A catalog of my disks might be a good project. I have filenames but no idea which copies are the good ones.'),
 ('P','Keep the original images somewhere safe. Make a working copy and start a short notes file beside each one. You can improve the catalog later.')]),
 ('CPM','What is a user area?',[
 ('J','I see references to A0 and A1 in the documentation. Are those separate drives or directories?'),
 ('M','The letter identifies the drive; the number is a user area. CP/M uses the user number as part of the directory entry.'),
 ('P','A directory listing in one area need not show files in another. When cataloging a disk I record both the drive and user number.'),
 ('J','That explains why I thought a file had disappeared when I changed areas.'),
 ('M','Exactly. Keep a note of the current area before drawing conclusions about missing files. Named directories can make that less confusing on systems that support them.'),
 ('L','I would put that in the newcomer help file with an example of A0 versus A1. A sentence is worth a page of mystery.')]),
 ('PROGRAM','A small test plan',[
 ('B','For a little file-listing utility I have three test files: an empty one, one record, and one with a partial last record. What else?'),
 ('M','Add a file whose length is an exact multiple of your buffer, and test the end-of-file return separately from an error.'),
 ('J','Would you keep all the test outputs? I am trying to learn from small changes rather than start over.'),
 ('B','Yes. Text output is easy to compare. Write down what you expect before running the new build.'),
 ('P','Keep the fixture files untouched and run against copies. Saves time when you discover your test program had side effects.'),
 ('M','And document the environment. A result on one machine is useful; a reproducible result is much more useful.')]),
 ('HARDWARE','Labeling old boards',[
 ('H','Found three boards in a box and two have no labels. I am making an inventory before trying to do anything with them.'),
 ('R','Photograph both sides and any visible revision markings. A photograph of the markings is better evidence than a remembered model name.'),
 ('B','Record connector orientation and visible jumper positions without changing them. That makes later comparisons easier.'),
 ('H','Good idea. I will assign each board an inventory number instead of guessing what it is.'),
 ('P','Keep the photographs and notes together, using the same inventory number in the filenames.'),
 ('H','Much less exciting than plugging things in, but I can do this on a rainy afternoon without risking any hardware.')]),
 ('SOFTWARE','One page of help',[
 ('L','I like utilities with a single-page quick-start note. What do you want to see on that page?'),
 ('J','An example that works without me having to guess which bits are filenames.'),
 ('M','Required system version, expected arguments, and whether it modifies the original file.'),
 ('B','One normal case and one error case. The second often tells you more than a whole list of options.'),
 ('P','Mention archive extraction requirements as well. It is frustrating to have the documentation but no way of opening the archive.'),
 ('L','That gives me a good template: purpose, requirements, example, effects, and where to get more help.')]),
 ('ARCHIVES','Keep the original copy',[
 ('P','A reminder for anyone sorting disk images: keep your original copy before reorganizing it. A tidy copy and a faithful copy serve different purposes.'),
 ('R','And keep a source note. Where did it come from? Was a date supplied by the owner or inferred from the files?'),
 ('H','A surprising number of my disks have handwritten labels that disagree with their contents. I would like to preserve that distinction.'),
 ('P','I list the label verbatim in one field and my description in another. I do not make the label more accurate by silently editing it.'),
 ('L','That is a useful convention for documents too. A new index can improve access without pretending to be the original index.'),
 ('R','Yes. Preserve the evidence and explain your interpretation separately.')]),
 ('RCPM-BBS','Making a friendly board',[
 ('F','When I set up a board, I try the first call as a newcomer. I want to know what somebody sees before they learn any commands.'),
 ('S','A short welcome, an obvious place to ask questions, and a friendly goodbye. That would do for me.'),
 ('L','An example of how to return to the main menu is helpful. Not everybody is using the same kind of terminal.'),
 ('J','Especially when there are single-letter commands. I always wonder if I can press Return or if it will do something unexpected.'),
 ('F','Good point. The help ought to distinguish the command interface from reading or entering messages.'),
 ('S','And when there is an empty forum, let people know it is fine to start the first discussion.')]),
 ('OFFTOPIC','A little weekend project',[
 ('S','What is everybody making this weekend? It need not have anything to do with computers.'),
 ('H','A shelf. The old computer pile has finally exceeded the shelf I made for it.'),
 ('L','A recipe notebook for my family. Real handwriting this time, no word processor.'),
 ('R','Sorting a box of photographs and trying to remember who is in them. I wish I had written more notes at the time.'),
 ('J','I am going to walk to the library and see what catches my eye. I spend enough of the week looking at screens.'),
 ('S','Those all sound like good reasons to log off for a bit. See you next time!')])]
def wrap(body):
    return textwrap.wrap(body,63,break_long_words=False,break_on_hyphens=False)
def encode(m):
    h=bytearray(b' '*128);h[126:]=b'\r\n'
    for at,value in [(0,f"{m['number']:04d} "),(5,f"{len(m['lines']):02d} "),(8,'1 '),
                     (11,dt.date.fromisoformat(m['date']).strftime('%m/%d/%y')),(34,m['from_name']),(65,m['to']),(96,m['subject'])]:
        b=value.encode('ascii')+b'\0';h[at:at+len(b)]=b
    b=b''.join(l.encode('ascii').ljust(64,b'\0') for l in m['lines'])
    assert all(len(l)<=63 for l in m['lines'])
    return bytes(h)+b+(bytes(64) if len(m['lines'])%2 else b'')
def cpmtext(s):
    b=s.replace('\n','\r\n').encode('ascii')+b'\x1a'
    return b+b'\x1a'*(-len(b)%128)
def build(out):
    out.mkdir(); base=out/'MESSAGE-BASE';base.mkdir();src=out/'SOURCE';src.mkdir()
    for name in ['build_starter.py','accounts.py','README.md']:shutil.copyfile(HERE/name,src/name)
    shutil.copyfile(HERE/'README.md',out/'README.md')
    forums=['PERSONAL']+[f for f,_,_ in THREADS]
    subjects=bytearray(b' '*384); subjects[:7]=b'09\0V43\0'
    for i,f in enumerate(forums,1):subjects[i*8:i*8+8]=f.encode().ljust(8)
    (base/'SUBJECTS.CCC').write_bytes(subjects);(base/'PERSONAL.MSG').write_bytes(b'')
    rows=[]
    for i,(f,title,posts) in enumerate(THREADS):
        forum=[]
        for j,(who,body) in enumerate(posts):
            m=dict(forum=f,number=j+1,uid=f+'-%02d'%(j+1),thread_id=f+'-01',
                   reply_to=forum[-1]['uid'] if forum else None,reply_to_number=j or None,
                   date=(dt.date(2026,12,8)+dt.timedelta(days=i+j*2)).isoformat(),
                   from_name=N[who],to=forum[-1]['from_name'] if forum else 'ALL',
                   subject=('Re: ' if j else '')+title,body=body,lines=wrap(body),simulated=True)
            assert len(m['subject'])<=29
            forum.append(m)
        (base/(f+'.MSG')).write_bytes(b''.join(encode(m) for m in forum));rows.extend(forum)
    (out/'messages.jsonl').write_text(''.join(json.dumps(m)+'\n' for m in rows),encoding='ascii')
    ac=seed(out/'ACCOUNT-SEED',{m['from_name'] for m in rows})
    (base/'BULLETIN.CCC').write_bytes(cpmtext('WELCOME TO HUMONGOUS RCP/M\n\nThis starter board includes 48 fictional sample messages.\nThe authors are simulated characters with locked accounts.\nThey cannot log in. Caller history records actual calls only.\nFeel free to start your own discussions!\n'))
    (base/'WELCOME.CCC').write_bytes(cpmtext('WELCOME, NEW CALLER!\n\nChoose a public forum to read or post messages.\nThe starter discussions are fictional examples; their authors\nare locked accounts, not real callers. PERSONAL is private mail.\nRead the bulletin for system announcements. Enjoy your visit!\n'))
    # Independent byte-walk of the summary and text records.
    for f in forums:
        data=(base/(f+'.MSG')).read_bytes();offset=0
        for m in [x for x in rows if x['forum']==f]:
            h=data[offset:offset+128];assert int(h[:4])==m['number'];n=int(h[5:7])
            assert h[8:11]==b'1 \0' and h[126:]==b'\r\n'
            for a,b,k in [(34,65,'from_name'),(65,96,'to'),(96,126,'subject')]:
                assert h[a:b].split(b'\0')[0].decode()==m[k]
            assert [data[offset+128+64*j:offset+192+64*j].split(b'\0')[0].decode() for j in range(n)]==m['lines']
            offset+=128+128*((n+1)//2)
        assert offset==len(data)
    assert verify_seed(out/'ACCOUNT-SEED',{m['from_name'] for m in rows})==9
    assert len(rows)==48 and all(n>=3 for n in collections.Counter(m['from_name'] for m in rows).values())
    assert not list(out.rglob('CALLERS.CCC'))
    (out/'manifest.json').write_text(json.dumps(dict(messages=len(rows),public_forums=8,private_forums=1,accounts=ac,
       simulated=True,files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(base.iterdir())}),indent=2)+'\n')
    (out/'VALIDATION.txt').write_text('PASS: 8 public forums, PERSONAL empty; 48 original starter messages.\nPASS: 9 matching # locked persona accounts and READ2 rows; all read counters zero.\nPASS: no CALLERS.CCC supplied.\nHost-side record checks passed. Native emulator qualification pending.\n')
if __name__=='__main__':build(Path(sys.argv[1]))
