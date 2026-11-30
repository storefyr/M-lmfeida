#!/usr/bin/env python3
# gen-sdl-jni.py <classes.jar> <SDL.java> <SDLGL.java> <out.c> <out-glfuncs.h>
#
# Genererer en JNI-native (libsdl-arcarm64.so) til arc's SDL2-backend.
# Upstream (Anuken/Arc backend-sdl) shipper kun linux64/macosx64/windows64,
# så vi bygger selv til Linux aarch64:
#  - native-metodesignaturer læses fra klasserne i jar'en (autoritativt)
#  - C-kroppe læses fra kommentarerne i arc's SDL.java / SDLGL.java
#    (jnigen-format: "public static native int SDL_Init(...); /* ... */")
#  - SDL_* symboler resolv'es ved runtime fra systemets libSDL2-2.0.so.0
#    (Requires: SDL2), gl* symboler fra vores libglshim.so (LD_PRELOAD)
# Ud: out.c (JNI-wrappere) + out-glfuncs.h (gl*-forwardere til glshim)
import re
import struct
import sys
import zipfile

jar_path, sdl_java, sdgl_java, out_c, out_h = sys.argv[1:6]
gl3h = sys.argv[6] if len(sys.argv) > 6 else None
gl3_declared = set()
gl3_protos = {}
if gl3h:
    _txt = open(gl3h).read()
    for m in re.finditer(r'GL_APICALL\s+(.+?)\s*GL_APIENTRY\s+(gl[A-Z]\w*)\s*\(([^;]*?)\)\s*;', _txt, re.S):
        gl3_protos[m.group(2)] = (' '.join(m.group(1).split()), m.group(3).strip())
        gl3_declared.add(m.group(2))

# ---------- læs native-metoder fra jar-klasser ----------
def class_natives(zf, name):
    cls = zf.read(name)
    pos = 0
    def u1():
        nonlocal pos; v = cls[pos]; pos += 1; return v
    def u2():
        nonlocal pos; v = struct.unpack('>H', cls[pos:pos+2])[0]; pos += 2; return v
    def u4():
        nonlocal pos; v = struct.unpack('>I', cls[pos:pos+4])[0]; pos += 4; return v
    u4(); u2(); u2()
    cp_count = u2()
    cp = [None] * cp_count
    i = 1
    while i < cp_count:
        t = u1()
        if t == 1:
            l = u2(); cp[i] = ('U', cls[pos:pos+l]); pos += l
        elif t in (7, 8, 16, 19, 20): cp[i] = (t, u2())
        elif t == 15: cp[i] = (t, u1(), u2())
        elif t in (3, 4): cp[i] = (t, u4())
        elif t in (5, 6): cp[i] = (t, 0); pos += 8; i += 1
        elif t in (9, 10, 11, 12, 17, 18): cp[i] = (t, u2(), u2())
        i += 1
    def utf(j): return cp[j][1].decode('utf8', 'replace')
    u2(); u2(); u2(); ic = u2(); pos += ic * 2
    fc = u2()
    for _ in range(fc):
        u2(); u2(); u2(); ac = u2()
        for _ in range(ac): u2(); l = u4(); pos += l
    mc = u2()
    out = {}
    for _ in range(mc):
        acc = u2(); name = utf(u2()); desc = utf(u2()); ac = u2()
        for _ in range(ac): u2(); l = u4(); pos += l
        if acc & 0x0100:
            out.setdefault(name, []).append(desc)
    return out

zf = zipfile.ZipFile(jar_path)
sdl_natives = class_natives(zf, 'arc/backend/sdl/jni/SDL.class')
sdgl_natives = class_natives(zf, 'arc/backend/sdl/jni/SDLGL.class')

# ---------- læs C-kroppe fra java-kilderne ----------
def parse_java(path):
    src = open(path).read()
    pat = re.compile(r'(?:public|private|protected)\s+static\s+native\s+([\w\[\]]+)\s+(\w+)\(([^)]*)\)\s*;\s*/\*(.*?)\*/', re.S)
    res = {}
    for ret, name, params, body in pat.findall(src):
        res.setdefault(name, []).append((ret, params.strip(), body))
    return res

sdl_src = parse_java(sdl_java)
sdgl_src = parse_java(sdgl_java)

# ---------- typemapping ----------
# java-typ -> (jni-paramtype, c-variabeltype, konvertering før body, frigivelse efter)
PRIM = {
    'void':    ('void', 'void', '', ''),
    'boolean': ('jboolean', 'int', '', ''),
    'byte':    ('jbyte', 'signed char', '', ''),
    'short':   ('jshort', 'short', '', ''),
    'char':    ('jchar', 'unsigned short', '', ''),
    'int':     ('jint', 'int', '', ''),
    'long':    ('jlong', 'jlong', '', ''),
    'float':   ('jfloat', 'float', '', ''),
    'double':  ('jdouble', 'double', '', ''),
}
OBJ = {
    'String':    ('jstring', 'const char *',
                  'const char *{n} = env->GetStringUTFChars({n}_j, 0);',
                  'env->ReleaseStringUTFChars({n}_j, {n});'),
    'String[]':  ('jobjectArray', 'jobjectArray', '', ''),
    'int[]':     ('jintArray', 'jint *',
                  'jint *{n} = env->GetIntArrayElements({n}_j, 0);',
                  'env->ReleaseIntArrayElements({n}_j, {n}, JNI_ABORT);'),
    'float[]':   ('jfloatArray', 'jfloat *',
                  'jfloat *{n} = env->GetFloatArrayElements({n}_j, 0);',
                  'env->ReleaseFloatArrayElements({n}_j, {n}, JNI_ABORT);'),
    'long[]':    ('jlongArray', 'jlong *',
                  'jlong *{n} = env->GetLongArrayElements({n}_j, 0);',
                  'env->ReleaseLongArrayElements({n}_j, {n}, JNI_ABORT);'),
    'ByteBuffer':  ('jobject', 'void *', 'void *{n} = getDirectBufferPointer(env, {n}_j);', ''),
    'IntBuffer':   ('jobject', 'void *', 'void *{n} = getDirectBufferPointer(env, {n}_j);', ''),
    'FloatBuffer': ('jobject', 'void *', 'void *{n} = getDirectBufferPointer(env, {n}_j);', ''),
    'LongBuffer':  ('jobject', 'void *', 'void *{n} = getDirectBufferPointer(env, {n}_j);', ''),
    'DoubleBuffer':('jobject', 'void *', 'void *{n} = getDirectBufferPointer(env, {n}_j);', ''),
    'Buffer':      ('jobject', 'void *', 'void *{n} = getDirectBufferPointer(env, {n}_j);', ''),
    'Object':    ('jobject', 'jobject', '', ''),
}

RET_JNI = {'void': 'void', 'boolean': 'jboolean', 'byte': 'jbyte', 'short': 'jshort',
           'char': 'jchar', 'int': 'jint', 'long': 'jlong', 'float': 'jfloat',
           'double': 'jdouble', 'String': 'jstring'}
RET_C = {'void': 'void', 'boolean': 'int', 'byte': 'signed char', 'short': 'short',
         'char': 'unsigned short', 'int': 'int', 'long': 'long', 'float': 'float',
         'double': 'double', 'String': 'const char *'}

def jni_mangle(s):
    return s.replace('_', '_1').replace('.', '_')

def jni_desc_mangle(desc):
    # JNI long-name: HotSpot's long_jni_name mapper KUN parameterdelen mellem
    # '(' og ')' - hverken parens eller returtypen efter ')' må med.
    # _ -> _1, / -> _, ; -> _2, [ -> _3
    params = desc[1:desc.index(')')]
    s = params.replace('_', '_1')
    s = s.replace('/', '_').replace(';', '_2').replace('[', '_3')
    return s

def parse_params(params):
    if not params:
        return []
    out = []
    for p in params.split(','):
        p = p.strip()
        parts = p.split()
        t, n = parts[0], parts[-1]
        out.append((t, n))
    return out

def gen_wrapper(cls_jni, mname, desc, body):
    # desc: (args)ret
    m = re.match(r'\((.*)\)(.*)', desc)
    argdescs = m.group(1)
    ret = m.group(2)
    # afkod args til java-typenavne via ret-mappen baglæns — nemmere: brug kildens params
    return None  # erstattes nedenfor

def desc_to_java(desc):
    # konverter jvm-descriptor til java-typenavn
    prim = {'V': 'void', 'Z': 'boolean', 'B': 'byte', 'S': 'short', 'C': 'char',
            'I': 'int', 'J': 'long', 'F': 'float', 'D': 'double'}
    if desc in prim:
        return prim[desc]
    if desc.startswith('['):
        inner = desc[1:]
        if inner in prim:
            return prim[inner] + '[]'
        if inner == 'Ljava/lang/String;':
            return 'String[]'
        return 'Object'
    if desc == 'Ljava/lang/String;':
        return 'String'
    if 'nio' in desc and ('Buffer' in desc):
        return 'Buffer'
    return 'Object'

def gen(cls_jni, mname, desc, javasrc, is_gl, overload):
    m = re.match(r'\((.*)\)(.*)', desc)
    argdescs = re.findall(r'(\[+(?:L[^;]+;|[VZBCSIJFD])|L[^;]+;|[VZBCSIJFD])', m.group(1))
    retdesc = m.group(2)
    if mname not in javasrc:
        raise Exception('metode %s ikke i java-kilde' % mname)
    # vælg den overload i java-kilden der matcher deskriptoren
    want = [desc_to_java(ad) for ad in argdescs]
    cand = None
    for jret0, jparams, body in javasrc[mname]:
        got = [t for t, n in parse_params(jparams)]
        if got == want:
            cand = (jret0, jparams, body)
            break
    if cand is None:
        cand = javasrc[mname][0]
    jret, jparams, body = cand
    params = parse_params(jparams)
    # antal skal matche descriptor
    assert len(params) == len(argdescs), (mname, params, argdescs)
    jret_jni = RET_JNI.get(jret, 'jobject')
    lines = []
    jparams_c = []
    convs = []
    releases = []
    for (jt, n), ad in zip(params, argdescs):
        jt2 = desc_to_java(ad)
        assert jt == jt2 or (jt.endswith('[]') and jt2.endswith('[]')) or (jt in OBJ and jt2 in OBJ) or jt2 == 'Object', (mname, jt, jt2)
        if jt in PRIM:
            jparams_c.append('%s %s' % (PRIM[jt][0], n))
        else:
            jt = jt2 if (jt2 in OBJ or jt in OBJ) else jt
            if jt not in OBJ:
                jt = 'Object'
            entry = OBJ[jt]
            if entry[2]:
                jparams_c.append('%s %s_j' % (entry[0], n))
                convs.append(entry[2].format(n=n))
                if entry[3]:
                    releases.append(entry[3].format(n=n))
            else:
                jparams_c.append('%s %s' % (entry[0], n))
    name = 'Java_%s_%s' % (jni_mangle(cls_jni), jni_mangle(mname))
    if overload:
        name += '__' + jni_desc_mangle(desc)
    if mname == 'SDL_PollEvent' and not overload:
        # diagnostik: log kun QUIT (0x100) og WINDOW (0x200) events, så vi kan se
        # hvad der får spillet til at lukke ned (f.eks. compositor close -> quit)
        body = body.replace('if(SDL_PollEvent(&e)){',
            'if(SDL_PollEvent(&e)){ if(e.type == 0x100 || e.type == 0x200) fprintf(stderr, "[sdl] event type=0x%x win=0x%x d1=%d d2=%d\\n", e.type, e.window.event, e.window.data1, e.window.data2);')
    if is_gl and mname == 'init':
        # arc's SDLGL.init() returnerer NULL ved succes og en fejlstreng ved fejl
        # (SdlGraphics kaster "GLEW failed to initialize: <streng>" hvis != null).
        # Uden GLEW tjekker vi i stedet at der virkelig er en aktuel GLES-kontekst.
        body = ('const char *v = (const char *)glGetString(0x1F02); /* GL_VERSION */\n'
                '        if(!v) return env->NewStringUTF("glGetString(GL_VERSION) returned NULL");\n'
                '        return NULL;')
    lines.append('JNIEXPORT %s JNICALL %s(JNIEnv *env, jclass clazz%s)' % (
        jret_jni, name, ''.join(', ' + p for p in jparams_c)))
    lines.append('{')
    lines.extend('    ' + c for c in convs)
    for bl in body.strip().splitlines():
        lines.append('    ' + bl.replace('env->NewStringUTF(', 'jstr(env, '))
    lines.extend('    ' + r for r in releases)
    lines.append('}')
    return '\n'.join(lines)

# ---------- generer C ----------
out = []
out.append('/* autogenereret af scripts/gen-sdl-jni.py - rediger ikke */')
out.append('#include <jni.h>')
out.append('#include <SDL.h>')
out.append('#include <stdlib.h>')
out.append('#include <string.h>')
out.append('#include <stdio.h>')
out.append('')
out.append('static jclass IAEClass;')
out.append('/* kompileres som C++ (g++), så jnigen-kroppene kan bruge env->... direkte */')
out.append('static void *getDirectBufferPointer(JNIEnv *env, jobject buf){ return buf ? env->GetDirectBufferAddress(buf) : NULL; }')
out.append('static void nativeClassInit(JNIEnv *env){ if(!IAEClass) IAEClass = (jclass)env->NewGlobalRef(env->FindClass("java/lang/IllegalArgumentException")); }')
out.append('/* NewStringUTF(NULL) crasher i strlen - returner Java-null i stedet */')
out.append('static jstring jstr(JNIEnv *env, const char *s){ return s ? env->NewStringUTF(s) : (jstring)0; }')
out.append('/* GL-typer brugt i kroppene */')
out.append('typedef unsigned int GLenum; typedef unsigned int GLbitfield; typedef unsigned char GLboolean;')
out.append('typedef int GLint; typedef int GLsizei; typedef unsigned int GLuint; typedef unsigned char GLubyte;')
out.append('typedef float GLfloat; typedef double GLdouble; typedef void GLvoid;')
out.append('')

# gl*-prototyper (K&R-style, resolv'es fra libglshim.so ved load)
gl_names = set()
for n in sdgl_natives:
    if n.startswith('gl'):
        gl_names.add(n)
for src in (sdgl_src, sdl_src):
    for entries in src.values():
        for e in entries:
            for tok in re.findall(r'\bgl[A-Z]\w*', e[2]):
                gl_names.add(tok)
out.append('extern "C" {')
out.append('/* gl*-prototyper kommer fra GLES3/gl3.h; kun EXT/OES-varianter deklareres her */')
if gl3h:
    out.append('#include <GLES3/gl3.h>')
for n in sorted(gl_names):
    if gl3h and n in gl3_declared:
        continue
    out.append('extern int %s(...);' % n)
out.append('')

def emit_all(cls_jni, natives, src, is_gl):
    for mname, descs in natives.items():
        for d in descs:
            out.append(gen(cls_jni, mname, d, src, is_gl, len(descs) > 1))
            out.append('')

emit_all('arc.backend.sdl.jni.SDL', sdl_natives, sdl_src, False)
emit_all('arc.backend.sdl.jni.SDLGL', sdgl_natives, sdgl_src, True)
out.append('}')

open(out_c, 'w').write('\n'.join(out))

# ---------- glfuncs.h til glshim ----------
DESC_C = {'V': 'void', 'Z': 'int', 'B': 'signed char', 'S': 'short', 'C': 'unsigned short',
          'I': 'int', 'J': 'long', 'F': 'float', 'D': 'double',
          'Ljava/lang/String;': 'const char *', '[I': 'int *', '[F': 'float *', '[J': 'long *'}

def desc_c(d):
    if d in DESC_C:
        return DESC_C[d]
    if d.startswith('['):
        return 'void *'
    if 'Buffer' in d or d == 'Ljava/lang/Object;' or d == 'Ljava/lang/String;':
        return 'void *' if 'Buffer' in d or 'Object' in d else 'const char *'
    return 'void *'

def split_params(params):
    if not params or params == 'void':
        return []
    parts, depth, cur = [], 0, ''
    for ch in params:
        if ch == '(':
            depth += 1
        elif ch == ')':
            depth -= 1
        if ch == ',' and depth == 0:
            parts.append(cur.strip())
            cur = ''
        else:
            cur += ch
    if cur.strip():
        parts.append(cur.strip())
    return parts

gl = ['/* autogenereret af gen-sdl-jni.py */',
      '#include <GLES3/gl3.h> /* rigtige prototyper: forwardere må ikke gætte arg-typer */',
      '']
for n in sorted(gl_names):
    if n in gl3_protos:
        # rigtig prototype fra gl3.h - korrekt antal/typer af argumenter
        ret, params = gl3_protos[n]
        ps = split_params(params)
        args = ', '.join(ps) if ps else 'void'
        names = ', '.join(re.search(r'(\w+)\s*$', p).group(1) for p in ps) if ps else ''
        gl.append('static %s (*p_%s)(%s);' % (ret, n, args))
        call = 'p_%s(%s)' % (n, names)
        gl.append('%s %s(%s){ if(!p_%s){ p_%s = (%s (*)(%s))resolve("%s"); if(!p_%s) p_%s = (%s (*)(%s))noop; } %s; }' % (
            ret, n, args, n, n, ret, args, n, n, n, ret, args,
            ('return ' + call) if ret != 'void' else call))
        continue
    if n not in sdgl_natives:
        gl.append('W0(void, %s)' % n)
        continue
    m = re.match(r'\((.*)\)(.*)', sdgl_natives[n][0])
    argdescs, retdesc = m.group(1), m.group(2)
    args = []
    if argdescs:
        # split descriptors korrekt (objekter har ;)
        descs = re.findall(r'(\[+(?:L[^;]+;|[VZBCSIJFD])|L[^;]+;|[VZBCSIJFD])', argdescs)
        for i, ad in enumerate(descs):
            args.append('%s, a%d' % (desc_c(ad), i + 1))
    ret = desc_c(retdesc)
    nargs = len(args)
    macro = 'W%d' % nargs
    params = ''.join(', %s' % a for a in args)
    gl.append('%s(%s, %s%s)' % (macro, ret, n, params))
open(out_h, 'w').write('\n'.join(gl) + '\n')

print('gen OK: %s (%d SDL + %d SDLGL natives, %d gl-funktioner)' % (
    out_c, len(sdl_natives), len(sdgl_natives), len(gl_names)))
