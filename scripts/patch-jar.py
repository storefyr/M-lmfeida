#!/usr/bin/env python3
# Patch the pinned Mindustry BE desktop jar (Mindustry-BE-Desktop-28069.jar) so that
# arc's SdlApplication.init() always takes the GLES branch
# (GLES.createCapabilities() + SdlGLESProvider) instead of the desktop-GL branch
# (GL.create + GL.createCapabilities + SdlGLProvider).
#
# Rationale: on Sailfish OS the only working GL stack is OpenGL ES via
# libhybris/Mali, so the SDL EGL context we get is an ES context. LWJGL's
# desktop-GL capabilities then contain NULL function pointers and the JVM
# aborts with "No context is current or a function that is not available...".
# The GLES branch needs no extra setup on Linux: LWJGL's GLES class auto-loads
# libGLESv2.so.2 and libEGL.so.1 (both present on SFOS; our EGL shim is already
# in the process via LD_PRELOAD under the soname libEGL.so.1).
#
# The patch is minimal and constant-pool-free: init() contains
#   ...; iload_1; ifeq ->desktop; GLES.createCapabilities(); pop; new SdlGLESProvider; ...
# We NOP the 4-byte "iload_1; ifeq" so control always falls through into the
# GLES branch. Fails loudly if the expected bytecode is not found, so an
# upstream jar bump cannot produce a silently broken jar.
import io
import os
import shutil
import struct
import sys
import zipfile

jar_path = sys.argv[1]
cls_path = 'arc/backend/sdl/SdlApplication.class'

data = open(jar_path, 'rb').read()
z = zipfile.ZipFile(io.BytesIO(data))
cls = z.read(cls_path)
z.close()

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
def mref(j):
    e = cp[j]
    assert e[0] in (9, 10, 11)
    return cn(e[1]) + '.' + nt(e[2])[0] + ':' + nt(e[2])[1]

def find_mref(name):
    for j in range(1, cp_count):
        if cp[j] and cp[j][0] in (9, 10, 11) and mref(j) == name:
            return j
    return None

# --- walk to methods, find init() Code attribute ---
u2(); u2(); u2()
ic = u2(); pos += ic * 2
fc = u2()
for _ in range(fc):
    u2(); u2(); u2()
    ac = u2()
    for _ in range(ac):
        u2(); l = u4(); pos += l
mc = u2()
init_code = None
for _ in range(mc):
    u2(); name = utf(u2()); desc = utf(u2())
    ac = u2()
    for _ in range(ac):
        an = utf(u2()); l = u4()
        if an == 'Code':
            u2(); u2()
            cl = u4()
            cb = cls[pos:pos+cl]; pos += cl
            et = u2()
            for _ in range(et):
                u2(); u2(); u2(); u2()
            at = u2()
            for _ in range(at):
                u2(); al = u4(); pos += al
            if name == 'init':
                init_code = cb
        else:
            pos += l
assert init_code, 'init() not found'

code = bytearray(init_code)

# --- locate invokestatic GLES.createCapabilities ---
i_gles_cc = find_mref('org/lwjgl/opengles/GLES.createCapabilities:()Lorg/lwjgl/opengles/GLESCapabilities;')
assert i_gles_cc, 'GLES.createCapabilities cp entry missing'
off = None
for p in range(len(code) - 2):
    if code[p] == 0xb8 and struct.unpack('>H', code[p+1:p+3])[0] == i_gles_cc:
        off = p
        break
assert off is not None, 'GLES.createCapabilities call not found in init()'

# --- verify the surrounding bytecode matches the expected shape ---
assert code[off-4] == 0x1b, 'expected iload_1 before branch'                       # iload_1
assert code[off-3] == 0x99, 'expected ifeq before GLES branch'                     # ifeq
operand = struct.unpack('>h', bytes(code[off-2:off]))[0]
assert (off - 3) + operand == off + 17, 'ifeq target not the desktop branch'      # -> desktop branch
assert code[off] == 0xb8                                                            # invokestatic
assert code[off+3] == 0x57, 'expected pop after createCapabilities'                # pop
assert code[off+4] == 0xbb, 'expected new SdlGLESProvider'                         # new
new_idx = struct.unpack('>H', bytes(code[off+5:off+7]))[0]
assert cn(new_idx) == 'arc/backend/sdl/SdlGLESProvider', 'new class mismatch: ' + cn(new_idx)
assert code[off+7] == 0x59, 'expected dup'                                         # dup
assert code[off+8] == 0xb7, 'expected invokespecial <init>'                        # invokespecial
init_idx = struct.unpack('>H', bytes(code[off+9:off+11]))[0]
assert mref(init_idx) == 'arc/backend/sdl/SdlGLESProvider.<init>:()V', 'init mref mismatch'
assert code[off+11] == 0xb3, 'expected putstatic Core.glProvider'                 # putstatic
ps_idx = struct.unpack('>H', bytes(code[off+12:off+14]))[0]
assert mref(ps_idx) == 'arc/Core.glProvider:Larc/graphics/gl/GLProvider;', 'putstatic mismatch'

# --- apply the patch: NOP the 4-byte "iload_1; ifeq" ---
code[off-4:off] = b'\x00\x00\x00\x00'

# --- write the patched code back into the class bytes ---
raw = bytes(cls)
occurrences = [k for k in range(len(raw)) if raw.startswith(bytes(init_code), k)]
assert len(occurrences) == 1, 'init code not uniquely locatable in class file'
raw_off = occurrences[0]
patched = bytearray(raw)
patched[raw_off:raw_off+len(code)] = code
assert len(patched) == len(raw)
diffs = [i for i in range(len(raw)) if raw[i] != patched[i]]
assert all(raw_off + off - 4 <= i < raw_off + off for i in diffs), 'unexpected bytes changed: %r' % diffs
assert patched[raw_off+off-4:raw_off+off] == b'\x00\x00\x00\x00', 'branch bytes not fully NOPed'

# --- rewrite the jar ---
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
print('patched OK: %s -> %s init() offset %d-%d NOPed (GLES branch forced)' % (jar_path, cls_path, off-4, off-1))
