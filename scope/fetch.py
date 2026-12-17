"""Prepare pinned public sources, decoding only the numeric rows in archive member W."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
from pathlib import Path
import re
import struct
from tempfile import TemporaryDirectory
import time
import urllib.request
import zlib
import numpy as np
from .materials import PAPER, NOTEBOOK, DATA, SOURCE
from .benchmark import BOOK, BOOK_SHA
from .record import filehash

END=389498103+86
STEP=4194304
SIZE=539798604
N=24174022
PARTS=Path(__file__).with_name('chunks.sha256')


def require(ok,msg="Input format differs from the pinned release"):
    if not ok: raise ValueError(msg)


def present(file,sha):
    if not file.exists(): return False
    require(filehash(file)==sha,"Digest mismatch. Keep the original and use a fresh cache: "+file.name)
    return True


def obtain(file,url,sha,local,offset=None):
    if present(file,sha):return
    if local: raise FileNotFoundError(file)
    cap=64*1024*1024
    headers={"User-Agent":"RepliScope/1.0", "Accept-Encoding":"identity"}
    if offset is not None:
        cap=min(STEP,END-offset)
        span=f"{offset}-{offset+cap-1}"
        headers["Range"]="bytes="+span
    for attempt in range(4):
        try:
            req=urllib.request.Request(url,headers=headers)
            with urllib.request.urlopen(req,timeout=125) as r:
                if offset is not None:
                    require(r.headers.get("Content-Range")==f"bytes {span}/{SIZE}",
                            "Range request unsupported. Supply --archive with the authors' zip.")
                content=r.read(cap+1)
            require(len(content)<=cap and hashlib.sha256(content).hexdigest()==sha,
                    "Unexpected release or partial download for "+file.name)
            break
        except (OSError,ValueError):
            if attempt==3: raise
            time.sleep(2**attempt)
    with file.open('xb') as f:f.write(content)


def chunks(cache,archive,local):
    entries=[x.split() for x in PARTS.read_text(encoding="ascii").splitlines()]
    require(len(entries)==(END+STEP-1)//STEP)
    if archive:
        with Path(archive).open('rb') as f:
            for i,(sha,name) in enumerate(entries):
                content=f.read(min(STEP,END-i*STEP))
                require(hashlib.sha256(content).hexdigest()==sha,"Unexpected ZIP content at "+name)
                yield content
    else:
        def get(item):
            i,(sha,name)=item
            require(name==f"chunk{i:03}")
            obtain(cache/name,DATA,sha,local,offset=i*STEP)
        with ThreadPoolExecutor(4) as pool:
            for i,_ in enumerate(pool.map(get,enumerate(entries))):
                if i%16==0:print(f"Verified {i+1} of {len(entries)} archive ranges",flush=True)
        for sha,name in entries:
            yield (cache/name).read_bytes()


def inflate(pieces):
    stream=zlib.decompressobj(-15)
    crc=length=0
    for i,b in enumerate(pieces):
        if not i:
            require(b[:4]==b'PK\x03\x04' and b[30:70]==b'teamsize_impact_disrup_refAge_refPop.pkl')
            b=b[86:]
        d=stream.decompress(b,32000000)
        require(not stream.unconsumed_tail)
        crc=zlib.crc32(d,crc)
        length+=len(d)
        yield d
    require(stream.eof and length==1088208071 and crc==0x413c8b4d,"Archive member checksum failure")


def frames(pieces):
    left=b''
    for i,d in enumerate(inflate(pieces)):
        if i==0:
            require(d.startswith(b'\x80\x04'))
            d=d[2:]
        b=left+d
        off=0
        while off+9<=len(b):
            require(b[off]==149)
            end=off+9+struct.unpack_from('<Q',b,off+1)[0]
            if end>len(b):break
            yield b[off+9:end]
            off=end
        left=b[off:]
    require(not left)


# This decoder recognizes one fixed byte layout. It never imports pickle or executes the notebook.
ROW=re.compile(rb'\]\x94\((K.|M..|J....)(K.|M..|J....)G(.{8})G(.{8})h\x04h\x0aC\x08(.{8})\x94\x86\x94R\x94e',re.S)


def integer(b):
    return b[1] if b[0]==75 else int.from_bytes(b[1:],'little',signed=b[0]==74)


def decode(pieces,file):
    a=np.lib.format.open_memmap(file,mode='w+',dtype='<f8',shape=(N,5))
    count=0
    leftover=b''
    try:
        for i,frame in enumerate(frames(pieces)):
            if not i:
                require(frame[:3]==b']\x94(' and frame[28:51]==b'\x8c\x15numpy.core.multiarray' and frame[119:121]==b'C\x08')
                frame=frame[3:28]+b'h\x04h\x0a'+frame[119:]
            data=leftover+frame
            offset=0
            batch=[]
            for m in ROW.finditer(data):
                require(data[offset:m.start()]==(b'e(' if count and count%1000==0 else b''))
                t,c,d,age,pop=m.groups()
                batch.append((integer(t),integer(c),struct.unpack('>d',d)[0],
                              struct.unpack('>d',age)[0],struct.unpack('<d',pop)[0]))
                count+=1
                offset=m.end()
            if batch: a[count-len(batch):count]=batch
            leftover=data[offset:]
            require(len(leftover)<=120)
        require(leftover==b'e.' and count==N)
        a.flush()
    finally:
        del a


def prepare(folder,archive=None,local=False):
    cache=Path(folder)
    cache.mkdir(parents=True,exist_ok=True)
    for name,url,sha in [("wu.pdf",PAPER,SOURCE["wu.pdf"]),("wu.ipynb",NOTEBOOK,SOURCE["wu.ipynb"]),
                         ("s4.xlsx",BOOK,BOOK_SHA)]:
        obtain(cache/name,url,sha,local)
        print("Verified",name,flush=True)
    target=cache/"papers.npy"
    if not present(target,SOURCE[target.name]):
        with TemporaryDirectory(dir=cache) as stage:
            f=Path(stage)/target.name
            decode(chunks(cache,archive,local),f)
            require(present(f,SOURCE[target.name]))
            f.rename(target)
    print(f"Verified {N:,} author-supplied records. Ready for analysis.",flush=True)

