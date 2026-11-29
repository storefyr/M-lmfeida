#define _GNU_SOURCE
#include <dlfcn.h>

typedef void *vp;
typedef int i32;
typedef unsigned int u32;
typedef long i64;
typedef unsigned char b8;

#define EGL_NONE 0x3038
#define EGL_RENDERABLE_TYPE 0x3040
#define EGL_OPENGL_BIT 0x0008
#define EGL_OPENGL_ES2_BIT 0x0004
#define EGL_OPENGL_ES3_BIT_KHR 0x0040
#define EGL_OPENGL_API 0x308E
#define EGL_OPENGL_ES_API 0x30A0
#define EGL_CONTEXT_PROFILE_MASK_KHR 0x30FD
#define EGL_CONTEXT_OPENGL_ES_PROFILE_BIT_KHR 0x0004

static vp real_egl;

static void ensure_real(void){
    if(!real_egl) real_egl = dlopen("libEGL.so.1", RTLD_NOW | RTLD_LOCAL);
}

#define FWD(ret, name, proto, callargs) \
    static ret (*real_##name) proto; \
    ret name proto { \
        if(!real_##name){ ensure_real(); real_##name = (ret (*) proto) dlsym(real_egl, #name); } \
        return real_##name callargs; \
    }

FWD(vp, eglGetDisplay, (vp a), (a))
FWD(b8, eglInitialize, (vp a, i32 *b, i32 *c), (a, b, c))
FWD(b8, eglTerminate, (vp a), (a))
FWD(vp, eglGetProcAddress, (const char *a), (a))
FWD(b8, eglDestroyContext, (vp a, vp b), (a, b))
FWD(vp, eglCreatePbufferSurface, (vp a, vp b, const i32 *c), (a, b, c))
FWD(vp, eglCreateWindowSurface, (vp a, vp b, vp c, const i32 *d), (a, b, c, d))
FWD(vp, eglCreatePlatformWindowSurface, (vp a, vp b, vp c, const i64 *d), (a, b, c, d))
FWD(b8, eglDestroySurface, (vp a, vp b), (a, b))
FWD(b8, eglMakeCurrent, (vp a, vp b, vp c, vp d), (a, b, c, d))
FWD(b8, eglSwapBuffers, (vp a, vp b), (a, b))
FWD(b8, eglSwapInterval, (vp a, i32 b), (a, b))
FWD(const char *, eglQueryString, (vp a, i32 b), (a, b))
FWD(b8, eglGetConfigAttrib, (vp a, vp b, i32 c, i32 *d), (a, b, c, d))
FWD(b8, eglWaitNative, (i32 a), (a))
FWD(b8, eglWaitGL, (void), ())
FWD(i32, eglGetError, (void), ())
FWD(vp, eglGetCurrentSurface, (i32 a), (a))
FWD(b8, eglSurfaceAttrib, (vp a, vp b, i32 c, i32 d), (a, b, c, d))
FWD(b8, eglQueryDevicesEXT, (i32 a, vp *b, i32 *c), (a, b, c))
FWD(vp, eglGetPlatformDisplayEXT, (u32 a, vp b, const i32 *c), (a, b, c))
FWD(vp, eglGetPlatformDisplay, (u32 a, vp b, const i64 *c), (a, b, c))
FWD(i32, eglGetDisplayAttrib, (vp a, i32 b, i32 *c), (a, b, c))
FWD(vp, eglCreateSyncKHR, (vp a, u32 b, const i32 *c), (a, b, c))
FWD(vp, eglCreateSync, (vp a, u32 b, const i64 *c), (a, b, c))
FWD(b8, eglDestroySyncKHR, (vp a, vp b), (a, b))
FWD(b8, eglDestroySync, (vp a, vp b), (a, b))
FWD(i32, eglDupNativeFenceFDANDROID, (vp a, vp b), (a, b))
FWD(b8, eglWaitSyncKHR, (vp a, vp b, i32 c, i32 d), (a, b, c, d))
FWD(b8, eglClientWaitSyncKHR, (vp a, vp b, i32 c, i32 d), (a, b, c, d))
FWD(b8, eglWaitSync, (vp a, vp b, i32 c), (a, b, c))
FWD(b8, eglQuerySync, (vp a, vp b, i32 c, i32 *d), (a, b, c, d))
FWD(b8, eglGetSyncAttrib, (vp a, vp b, i32 c, i32 *d), (a, b, c, d))
FWD(b8, eglBindTexImage, (vp a, vp b, i32 c, i32 d), (a, b, c, d))
FWD(b8, eglReleaseTexImage, (vp a, vp b, i32 c), (a, b, c))
FWD(b8, eglSwapBuffersWithDamageKHR, (vp a, vp b, i32 *c, i32 d), (a, b, c, d))
FWD(b8, eglSetSwapRectangleANDROID, (vp a, vp b, i32 c, i32 d, i32 e, i32 f, i32 g, i32 h), (a, b, c, d, e, f, g, h))

b8 eglBindAPI(u32 api){
    static b8 (*real_fn)(u32);
    if(!real_fn){ ensure_real(); real_fn = (b8 (*)(u32)) dlsym(real_egl, "eglBindAPI"); }
    if(api == EGL_OPENGL_API) api = EGL_OPENGL_ES_API;
    return real_fn(api);
}

b8 eglChooseConfig(vp display, const i32 *attribs, vp configs, i32 size, i32 *num){
    static b8 (*real_fn)(vp, const i32 *, vp, i32, i32 *);
    if(!real_fn){ ensure_real(); real_fn = (b8 (*)(vp, const i32 *, vp, i32, i32 *)) dlsym(real_egl, "eglChooseConfig"); }
    i32 buf[64];
    if(attribs){
        int i, j = 0;
        for(i = 0; attribs[i] != EGL_NONE && j < 62; i += 2){
            buf[j++] = attribs[i];
            i32 v = attribs[i + 1];
            if(attribs[i] == EGL_RENDERABLE_TYPE && (v & EGL_OPENGL_BIT))
                v = (v & ~EGL_OPENGL_BIT) | EGL_OPENGL_ES2_BIT | EGL_OPENGL_ES3_BIT_KHR;
            buf[j++] = v;
        }
        buf[j] = EGL_NONE;
        attribs = buf;
    }
    return real_fn(display, attribs, configs, size, num);
}

vp eglCreateContext(vp display, vp config, vp share, const i32 *attribs){
    static vp (*real_fn)(vp, vp, vp, const i32 *);
    if(!real_fn){ ensure_real(); real_fn = (vp (*)(vp, vp, vp, const i32 *)) dlsym(real_egl, "eglCreateContext"); }
    i32 buf[64];
    if(attribs){
        int i, j = 0;
        for(i = 0; attribs[i] != EGL_NONE && j < 62; i += 2){
            buf[j++] = attribs[i];
            i32 v = attribs[i + 1];
            if(attribs[i] == EGL_CONTEXT_PROFILE_MASK_KHR)
                v = EGL_CONTEXT_OPENGL_ES_PROFILE_BIT_KHR;
            buf[j++] = v;
        }
        buf[j] = EGL_NONE;
        attribs = buf;
    }
    return real_fn(display, config, share, attribs);
}
