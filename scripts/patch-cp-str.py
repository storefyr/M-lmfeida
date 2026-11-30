#!/usr/bin/env python3
# patch-cp-str.py <jar> <class-entry> <old>=<new> [<old>=<new> ...]
#
# Udskifter constant-pool Utf8-strenge (helt præcist match) i én class i en jar.
# Bruges til at få arc's Shader.preprocess() (Mindustry v160.8 / Arc@7445105cd2)
# til at vælge "#version 300 es" i stedet for "150"/"130" (desktop-GLSL), som
# Mali's ES-kompiler afviser ("only supports up to version '320 es'").
#
# Kun constant pool-området genskrives; resten af class-filen er byte-identisk
# (class-filer refererer cp via indekser, ikke byte-offsets, så det er sikkert).
# fejler højlydt hvis en forventet streng ikke findes - så et upstream-bump ikke
# kan producere en stille forkert jar.
import io
import shutil
import struct
import sys
import zipfile

jar_path, cls_path = sys.argv[1], sys.argv[2]
def unesc(s):
    return s.replace('\\n', '\n').replace('\\t', '\t').replace('\\\\', '\\')

pairs = []
for a in sys.argv[3:]:
    old, new = a.split('=', 1)
    pairs.append((unesc(old).encode('utf8'), unesc(new).encode('utf8')))

data = open(jar_path, 'rb').read()
zin = zipfile.ZipFile(io.BytesIO(data))
cls = zin.read(cls_path)
zin.close()

pos = 0
def u2():
    global pos
    v = struct.unpack('>H', cls[pos:pos+2])[0]; pos += 2; return v
def u4():
    global pos
    v = struct.unpack('>I', cls[pos:pos+4])[0]; pos += 4; return v

assert u4() == 0xCAFEBABE, 'not a class file'
u2(); u2()
cp_count = u2()
cp_start = pos
cp = [None] * cp_count
i = 1
while i < cp_count:
    t = cls[pos]; pos += 1
    if t == 1:
        l = u2(); cp[i] = (1, cls[pos:pos+l]); pos += l
    elif t in (7, 8, 16, 19, 20):
        cp[i] = (t, u2())
    elif t == 15:
        cp[i] = (t, cls[pos], u2()); pos += 1
    elif t in (3, 4):
        cp[i] = (t, u4())
    elif t in (5, 6):
        cp[i] = (t, cls[pos:pos+8]); pos += 8; i += 1
    elif t in (9, 10, 11, 12, 17, 18):
        cp[i] = (t, u2(), u2())
    else:
        raise Exception('bad cp tag %d at %d' % (t, pos))
    i += 1
cp_end = pos

changed = 0
for old, new in pairs:
    hits = [j for j in range(1, cp_count) if cp[j] and cp[j][0] == 1 and cp[j][1] == old]
    assert hits, 'Utf8 %r ikke fundet i %s' % (old, cls_path)
    for j in hits:
        cp[j] = (1, new)
        changed += 1

out = bytearray()
out += cls[:8]  # magic + version
out += struct.pack('>H', cp_count)
for j in range(1, cp_count):
    if cp[j] is None:
        continue
    e = cp[j]
    out.append(e[0])
    if e[0] == 1:
        out += struct.pack('>H', len(e[1])) + e[1]
    elif e[0] in (7, 8, 16, 19, 20):
        out += struct.pack('>H', e[1])
    elif e[0] == 15:
        out.append(e[1]); out += struct.pack('>H', e[2])
    elif e[0] in (3, 4):
        out += struct.pack('>I', e[1])
    elif e[0] in (5, 6):
        out += e[1]
    else:
        out += struct.pack('>H', e[1]) + struct.pack('>H', e[2])
out += cls[cp_end:]
patched = bytes(out)
assert patched[:4] == cls[:4]

tmp = jar_path + '.patched'
zin = zipfile.ZipFile(io.BytesIO(data))
with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        b = zin.read(item.filename)
        if item.filename == cls_path:
            b = patched
        zout.writestr(item, b)
zin.close()
shutil.move(tmp, jar_path)
print('patched OK: %s -> %s (%d cp-strenge ændret: %s)' % (
    jar_path, cls_path, changed, ', '.join('%s->%s' % (o.decode(), n.decode()) for o, n in pairs)))
