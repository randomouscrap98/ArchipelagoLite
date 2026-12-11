import sys,gzip,struct
def cov(path):
    d=open(path,'rb').read()
    if d[:2]==b'\x1f\x8b': d=gzip.decompress(d)
    cps=set()
    if d[:2]==b'\x36\x04':
        mode=d[2]; n=512 if mode&1 else 256; h=d[3]
        if not mode&6: return None
        p=4+n*h; t=d[p:]
        i=0
        while i+1<len(t):
            v=struct.unpack('<H',t[i:i+2])[0]; i+=2
            if v not in (0xFFFF,0xFFFE): cps.add(v)
    elif d[:4]==b'\x72\xb5\x4a\x86':
        hs,flags,n,cs=struct.unpack('<IIII',d[8:24])
        if not flags&1: return None
        t=d[hs+n*cs:].decode('utf-8','replace')
        for ch in t:
            if ch not in '￿￾�': cps.add(ord(ch))
        # 0xFF separators are invalid utf8 -> replaced; ok
    else: return None
    return cps
quad=range(0x2596,0x25A0); eighth=[c for c in range(0x2581,0x2590) if c not in(0x2584,0x2588,0x258C)]+[0x2594,0x2595]
for p in sys.argv[1:]:
    c=cov(p)
    if c is None: print(p.split('/')[-1],'no-unicode-table'); continue
    q=sum(x in c for x in quad); e=sum(x in c for x in eighth); b=sum(x in c for x in range(0x2580,0x25A0))
    print(f"{p.split('/')[-1]:40} quad {q}/10 eighth {e}/{len(eighth)} block {b}/32")
