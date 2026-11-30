#!/usr/bin/env python3
# patch-sdl-exit.py <jar> [class-entry]
#
# Gør arc's SdlApplication.exit() til en no-op: exit() er kun
#   aload_0; iconst_0; putfield running; return   (running = false)
# Vi erstatter koden med bare `return` (+ NOPs), så et spuriøst Core.app.exit()
# ikke lukker spillet ned under load (vi så exit=0 ~2s efter start uden QUIT-
# event og uden undtagelse - kun exit() kan sætte running=false så).
#
# Bemærk: spillet kan så ikke lukkes via in-game "quit"; luk i stedet vinduet
# i Lipstick (invoker sender SIGTERM -> launcher kill -9'er java).
# Fejler højlydt hvis forventet bytecode ikke findes.
import io
import shutil
import struct
import sys
import zipfile

jar_path = sys.argv[1]
cls_path = sys.argv[2] if len(sys.argv) > 2 else 'arc/backend/sdl/SdlApplication.class'

data = open(jar_path, 'rb').read()
zin = zipfile.ZipFile(io.BytesIO(data))
cls = zin.read(cls_path)
zin.close()

pos = 0
def u1():
    global pos
    v = cls[pos]; pos += 1; return v
def u2():
    global pos
    v = struct.unpack('>H', cls[pos:pos+2])[0]; pos += 2; return v
def u4():
    global pos
    v = struct.unpack('>I', cls[pos:pos+4])[0]; pos += 4; return v

assert u4() == 0xCAFEBABE
u2(); u2()
cp_count = u2()
cp = [None] * cp_count
i = 1
while i < cp_count:
    t = u1()
    if t == 1:
        l = u2(); cp[i] = ('U', cls[pos:pos+l]); pos += l
    elif t in (7, 8, 16, 19, 20):
        cp[i] = (t, u2())
    elif t == 15:
        cp[i] = (t, u1(), u2())
    elif t in (3, 4):
        cp[i] = (t, u4())
    elif t in (5, 6):
        cp[i] = (t, 0); pos += 8; i += 1
    elif t in (9, 10, 11, 12, 17, 18):
        cp[i] = (t, u2(), u2())
    else:
        raise Exception('bad cp tag %d' % t)
    i += 1

def utf(j):
    return cp[j][1].decode('utf8', 'replace')
def cn(j):
    e = cp[j]
    assert e[0] == 7
    return utf(e[1])
def nt(j):
    e = cp[j]
    assert e[0] == 12
    return (utf(e[1]), utf(e[2]))
def fref(j):
    e = cp[j]
    assert e[0] == 9
    return cn(e[1]) + '.' + nt(e[2])[0]

# spring over felter til metoder
u2(); u2(); u2()
ic = u2(); pos += ic * 2
fc = u2()
for _ in range(fc):
    u2(); u2(); u2()
    ac = u2()
    for _ in range(ac):
        u2(); l = u4(); pos += l
mc = u2()
exit_code_off = None
for _ in range(mc):
    u2(); name = utf(u2()); desc = utf(u2())
    ac = u2()
    for _ in range(ac):
        an = utf(u2()); l = u4()
        if an == 'Code' and name == 'exit' and desc == '()V':
            u2(); u2()          # max_stack, max_locals
            cl = u4()
            exit_code_off = pos
            code = cls[pos:pos+cl]
            pos += cl
            et = u2()
            pos += et * 8       # exception table
            at = u2()
            for _ in range(at):
                u2(); al = u4(); pos += al   # code sub-attributes
            # forvent: aload_0; iconst_0; putfield running; return  (6 bytes)
            assert cl == 6, 'exit() code length %d != 6' % cl
            assert code[0] == 0x2a and code[1] == 0x03 and code[2] == 0xb5 and code[5] == 0xb1, \
                'exit() bytecode mismatch: %s' % code.hex()
            fidx = struct.unpack('>H', code[3:5])[0]
            assert fref(fidx) == 'arc/backend/sdl/SdlApplication.running', 'putfield target: ' + fref(fidx)
        else:
            pos += l
assert exit_code_off is not None, 'exit()V ikke fundet i ' + cls_path

patched = bytearray(cls)
# 5x nop + return: alt skal være reachable - NOPs efter return giver VerifyError
patched[exit_code_off:exit_code_off+6] = bytes([0x00, 0x00, 0x00, 0x00, 0x00, 0xb1])
assert len(patched) == len(cls)

tmp = jar_path + '.patched'
zin = zipfile.ZipFile(io.BytesIO(data))
with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        b = zin.read(item.filename)
        if item.filename == cls_path:
            b = bytes(patched)
        zout.writestr(item, b)
zin.close()
shutil.move(tmp, jar_path)
print('patched OK: %s -> %s exit() = return + NOPs (no-op)' % (jar_path, cls_path))
