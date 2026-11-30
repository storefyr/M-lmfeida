/* libGL.so.1 shim til Málmfeida på Sailfish OS.
 *
 * Stabil Mindustry v160.8 bruger arc's SDL2-backend, hvis native lib
 * (libsdl-arc64.so, inde i jar'en) er linket mod libGL.so.1 og loader alle
 * GL-funktioner via GLEW/glXGetProcAddressARB - altså desktop-GL, som ikke
 * findes på SFOS (kun EGL/GLES via libhybris). Derfor denne shim:
 *  - soname libGL.so.1, så både DT_NEEDED og dlopen("libGL.so.1") rammer den
 *    (vi ligger den i LD_PRELOAD ligesom eglshim)
 *  - glXGetProcAddressARB/glXGetProcAddress resolver alle navne via
 *    dlsym(libGLESv2.so.2) og falder tilbage til eglGetProcAddress (vores
 *    EGL-shim) - det er sådan GLEW henter hver eneste funktion
 *  - de 46 gl*-symboler som libsdl-arc64.so importerer direkte videresendes
 *    med korrekte prototyper til libGLESv2.so.2
 */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>

typedef unsigned int GLenum;
typedef unsigned char GLboolean;
typedef unsigned int GLbitfield;
typedef int GLint;
typedef int GLsizei;
typedef unsigned char GLubyte;
typedef unsigned int GLuint;
typedef float GLfloat;
typedef void GLvoid;

static void *gles = NULL;

static void *resolve(const char *name)
{
    if (!gles) {
        gles = dlopen("/usr/lib64/libGLESv2.so.2", RTLD_NOW | RTLD_GLOBAL);
        if (!gles)
            gles = dlopen("libGLESv2.so.2", RTLD_NOW | RTLD_GLOBAL);
    }
    void *p = gles ? dlsym(gles, name) : NULL;
    if (!p) {
        void *gp = dlsym(RTLD_DEFAULT, "eglGetProcAddress");
        if (gp)
            p = ((void *(*)(const char *))gp)(name);
    }
    if (!p && getenv("GLSHIM_DEBUG"))
        fprintf(stderr, "[glshim] resolve(%s) -> NULL (noop)\n", name);
    return p;
}

static long noop(void) { return 0; }

#define W0(ret, name) \
    static ret (*p_##name)(void); \
    ret name(void) { if (!p_##name) { p_##name = (ret (*)(void))resolve(#name); if (!p_##name) p_##name = (ret (*)(void))noop; } return p_##name(); }
#define W1(ret, name, T1, a1) \
    static ret (*p_##name)(T1); \
    ret name(T1 a1) { if (!p_##name) { p_##name = (ret (*)(T1))resolve(#name); if (!p_##name) p_##name = (ret (*)(T1))noop; } return p_##name(a1); }
#define W2(ret, name, T1, a1, T2, a2) \
    static ret (*p_##name)(T1, T2); \
    ret name(T1 a1, T2 a2) { if (!p_##name) { p_##name = (ret (*)(T1, T2))resolve(#name); if (!p_##name) p_##name = (ret (*)(T1, T2))noop; } return p_##name(a1, a2); }
#define W3(ret, name, T1, a1, T2, a2, T3, a3) \
    static ret (*p_##name)(T1, T2, T3); \
    ret name(T1 a1, T2 a2, T3 a3) { if (!p_##name) { p_##name = (ret (*)(T1, T2, T3))resolve(#name); if (!p_##name) p_##name = (ret (*)(T1, T2, T3))noop; } return p_##name(a1, a2, a3); }
#define W4(ret, name, T1, a1, T2, a2, T3, a3, T4, a4) \
    static ret (*p_##name)(T1, T2, T3, T4); \
    ret name(T1 a1, T2 a2, T3 a3, T4 a4) { if (!p_##name) { p_##name = (ret (*)(T1, T2, T3, T4))resolve(#name); if (!p_##name) p_##name = (ret (*)(T1, T2, T3, T4))noop; } return p_##name(a1, a2, a3, a4); }
#define W7(ret, name, T1, a1, T2, a2, T3, a3, T4, a4, T5, a5, T6, a6, T7, a7) \
    static ret (*p_##name)(T1, T2, T3, T4, T5, T6, T7); \
    ret name(T1 a1, T2 a2, T3 a3, T4 a4, T5 a5, T6 a6, T7 a7) { if (!p_##name) { p_##name = (ret (*)(T1, T2, T3, T4, T5, T6, T7))resolve(#name); if (!p_##name) p_##name = (ret (*)(T1, T2, T3, T4, T5, T6, T7))noop; } return p_##name(a1, a2, a3, a4, a5, a6, a7); }
#define W8(ret, name, T1, a1, T2, a2, T3, a3, T4, a4, T5, a5, T6, a6, T7, a7, T8, a8) \
    static ret (*p_##name)(T1, T2, T3, T4, T5, T6, T7, T8); \
    ret name(T1 a1, T2 a2, T3 a3, T4 a4, T5 a5, T6 a6, T7 a7, T8 a8) { if (!p_##name) { p_##name = (ret (*)(T1, T2, T3, T4, T5, T6, T7, T8))resolve(#name); if (!p_##name) p_##name = (ret (*)(T1, T2, T3, T4, T5, T6, T7, T8))noop; } return p_##name(a1, a2, a3, a4, a5, a6, a7, a8); }
#define W9(ret, name, T1, a1, T2, a2, T3, a3, T4, a4, T5, a5, T6, a6, T7, a7, T8, a8, T9, a9) \
    static ret (*p_##name)(T1, T2, T3, T4, T5, T6, T7, T8, T9); \
    ret name(T1 a1, T2 a2, T3 a3, T4 a4, T5 a5, T6 a6, T7 a7, T8 a8, T9 a9) { if (!p_##name) { p_##name = (ret (*)(T1, T2, T3, T4, T5, T6, T7, T8, T9))resolve(#name); if (!p_##name) p_##name = (ret (*)(T1, T2, T3, T4, T5, T6, T7, T8, T9))noop; } return p_##name(a1, a2, a3, a4, a5, a6, a7, a8, a9); }

W2(void, glBindTexture, GLenum, target, GLuint, texture)
W2(void, glBlendFunc, GLenum, sfactor, GLenum, dfactor)
W1(void, glClear, GLbitfield, mask)
W4(void, glClearColor, GLfloat, r, GLfloat, g, GLfloat, b, GLfloat, a)
W1(void, glClearStencil, GLint, s)
W4(void, glColorMask, GLboolean, r, GLboolean, g, GLboolean, b, GLboolean, a)
W8(void, glCopyTexImage2D, GLenum, target, GLint, level, GLenum, internalformat, GLint, x, GLint, y, GLsizei, width, GLsizei, height, GLint, border)
W8(void, glCopyTexSubImage2D, GLenum, target, GLint, level, GLint, xoffset, GLint, yoffset, GLint, x, GLint, y, GLsizei, width, GLsizei, height)
W1(void, glCullFace, GLenum, mode)
W2(void, glDeleteTextures, GLsizei, n, const GLuint *, textures)
W1(void, glDepthFunc, GLenum, func)
W1(void, glDepthMask, GLboolean, flag)
W1(void, glDisable, GLenum, cap)
W3(void, glDrawArrays, GLenum, mode, GLint, first, GLsizei, count)
W4(void, glDrawElements, GLenum, mode, GLsizei, count, GLenum, type, const GLvoid *, indices)
W1(void, glEnable, GLenum, cap)
W0(void, glFinish)
W0(void, glFlush)
W1(void, glFrontFace, GLenum, mode)
W2(void, glGenTextures, GLsizei, n, GLuint *, textures)
W2(void, glGetBooleanv, GLenum, pname, GLboolean *, data)
W0(GLenum, glGetError)
W2(void, glGetFloatv, GLenum, pname, GLfloat *, data)
W2(void, glGetIntegerv, GLenum, pname, GLint *, data)
W1(const GLubyte *, glGetString, GLenum, name)
W3(void, glGetTexParameterfv, GLenum, target, GLenum, pname, GLfloat *, params)
W3(void, glGetTexParameteriv, GLenum, target, GLenum, pname, GLint *, params)
W2(void, glHint, GLenum, target, GLenum, mode)
W1(GLboolean, glIsEnabled, GLenum, cap)
W1(GLboolean, glIsTexture, GLuint, texture)
W1(void, glLineWidth, GLfloat, width)
W2(void, glPixelStorei, GLenum, pname, GLint, param)
W2(void, glPolygonOffset, GLfloat, factor, GLfloat, units)
W1(void, glReadBuffer, GLenum, mode)
W7(void, glReadPixels, GLint, x, GLint, y, GLsizei, width, GLsizei, height, GLenum, format, GLenum, type, GLvoid *, data)
W4(void, glScissor, GLint, x, GLint, y, GLsizei, width, GLsizei, height)
W3(void, glStencilFunc, GLenum, func, GLint, ref, GLuint, mask)
W1(void, glStencilMask, GLuint, mask)
W3(void, glStencilOp, GLenum, fail, GLenum, zfail, GLenum, zpass)
W9(void, glTexImage2D, GLenum, target, GLint, level, GLint, internalformat, GLsizei, width, GLsizei, height, GLint, border, GLenum, format, GLenum, type, const GLvoid *, data)
W3(void, glTexParameterf, GLenum, target, GLenum, pname, GLfloat, param)
W3(void, glTexParameterfv, GLenum, target, GLenum, pname, const GLfloat *, params)
W3(void, glTexParameteri, GLenum, target, GLenum, pname, GLint, param)
W3(void, glTexParameteriv, GLenum, target, GLenum, pname, const GLint *, params)
W9(void, glTexSubImage2D, GLenum, target, GLint, level, GLint, xoffset, GLint, yoffset, GLsizei, width, GLsizei, height, GLenum, format, GLenum, type, const GLvoid *, data)
W4(void, glViewport, GLint, x, GLint, y, GLsizei, width, GLsizei, height)

/* glX-stubs: GLEW kører på Linux via glXGetProcAddressARB for ALLE funktioner */
void (*glXGetProcAddressARB(const GLubyte *name))(void)
{
    return (void (*)(void))resolve((const char *)name);
}
void (*glXGetProcAddress(const GLubyte *name))(void)
{
    return (void (*)(void))resolve((const char *)name);
}
const GLubyte *glXGetClientString(void *dpy, int name)
{
    (void)dpy; (void)name;
    return (const GLubyte *)"4.5 (GLES shim)";
}
int glXQueryVersion(void *dpy, int *major, int *minor)
{
    (void)dpy;
    if (major) *major = 1;
    if (minor) *minor = 4;
    return 1;
}

__attribute__((constructor))
static void glshim_init(void)
{
    if (getenv("GLSHIM_DEBUG")) {
        gles = dlopen("/usr/lib64/libGLESv2.so.2", RTLD_NOW | RTLD_GLOBAL);
        fprintf(stderr, "[glshim] loaded (soname libGL.so.1), libGLESv2 = %p\n", gles);
    }
}
