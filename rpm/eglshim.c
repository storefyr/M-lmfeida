#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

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
#define EGL_CONTEXT_CLIENT_VERSION 0x3098
#define EGL_CONTEXT_MAJOR_VERSION_KHR 0x30FB
#define EGL_SURFACE_TYPE 0x3033
#define EGL_WINDOW_BIT 0x0004

b8 eglBindAPI(u32 api);
vp eglChooseConfig(vp display, const i32 *attribs, vp configs, i32 size, i32 *num);
vp eglCreateContext(vp display, vp config, vp share, const i32 *attribs);
vp eglCreateWindowSurface(vp d, vp c, vp w, const i32 *a);
vp eglCreatePlatformWindowSurface(vp d, vp c, vp w, const i64 *a);

static vp real_egl;
static int dbg = -1;

static int shim_dbg(void){
    if(dbg < 0) dbg = getenv("EGLSHIM_DEBUG") ? 1 : 0;
    return dbg;
}

static void ensure_real(void){
    if(real_egl) return;
    static const char *paths[] = {
        "/usr/lib64/libEGL.so.1",
        "/usr/lib/libEGL.so.1",
        "/usr/lib64/libhybris/libEGL.so.1",
        "libEGL.so.1",
        NULL
    };
    for(int i = 0; paths[i]; i++){
        vp h = dlopen(paths[i], RTLD_NOW | RTLD_LOCAL);
        if(!h) continue;
        if(dlsym(h, "eglChooseConfig") == (vp)&eglChooseConfig){
            if(shim_dbg()) fprintf(stderr, "[eglshim] ensure_real: %s er shim selv - springer over\n", paths[i]);
            continue;
        }
        real_egl = h;
        if(shim_dbg()) fprintf(stderr, "[eglshim] real EGL = %s (%p)\n", paths[i], h);
        return;
    }
    if(shim_dbg()) fprintf(stderr, "[eglshim] ensure_real: fandt IKKE rigtig libEGL!\n");
}

#define FWD(ret, name, proto, callargs) \
    static ret (*real_##name) proto; \
    ret name proto { \
        if(!real_##name){ ensure_real(); if(real_egl) real_##name = (ret (*) proto) dlsym(real_egl, #name); } \
        return real_##name ? real_##name callargs : (ret)0; \
    }

FWD(vp, eglGetDisplay, (vp a), (a))
FWD(b8, eglInitialize, (vp a, i32 *b, i32 *c), (a, b, c))
FWD(b8, eglTerminate, (vp a), (a))
FWD(b8, eglDestroyContext, (vp a, vp b), (a, b))
FWD(vp, eglCreatePbufferSurface, (vp a, vp b, const i32 *c), (a, b, c))
FWD(vp, eglCreateWindowSurface, (vp a, vp b, vp c, const i32 *d), (a, b, c, d))
FWD(vp, eglCreatePlatformWindowSurface, (vp a, vp b, vp c, const i64 *d), (a, b, c, d))
FWD(b8, eglDestroySurface, (vp a, vp b), (a, b))

FWD(b8, eglSwapBuffers, (vp a, vp b), (a, b))
FWD(b8, eglSwapInterval, (vp a, i32 b), (a, b))

FWD(b8, eglGetConfigAttrib, (vp a, vp b, i32 c, i32 *d), (a, b, c, d))
FWD(b8, eglWaitNative, (i32 a), (a))
FWD(b8, eglWaitGL, (void), ())
FWD(i32, eglGetError, (void), ())
FWD(u32, eglQueryAPI, (void), ())
FWD(b8, eglGetConfigs, (vp a, vp *b, i32 c, i32 *d), (a, b, c, d))
FWD(b8, eglQuerySurface, (vp a, vp b, i32 c, i32 *d), (a, b, c, d))
FWD(b8, eglQueryContext, (vp a, vp b, i32 c, i32 *d), (a, b, c, d))
FWD(vp, eglGetCurrentContext, (void), ())
FWD(vp, eglGetCurrentDisplay, (void), ())
FWD(vp, eglGetCurrentSurface, (i32 a), (a))
FWD(b8, eglWaitClient, (void), ())
FWD(b8, eglReleaseThread, (void), ())
FWD(vp, eglCreatePixmapSurface, (vp a, vp b, vp c, const i32 *d), (a, b, c, d))
FWD(b8, eglCopyBuffers, (vp a, vp b, vp c), (a, b, c))
FWD(vp, eglCreateImage, (vp a, vp b, u32 c, vp d, const i32 *e), (a, b, c, d, e))
FWD(b8, eglDestroyImage, (vp a, vp b), (a, b))
FWD(vp, eglCreatePlatformPixmapSurface, (vp a, vp b, vp c, const i32 *d), (a, b, c, d))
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

const char *eglQueryString(vp d, i32 name){
    static const char *(*real_fn)(vp, i32);
    if(!real_fn){ ensure_real(); if(real_egl) real_fn = (const char *(*)(vp, i32))dlsym(real_egl, "eglQueryString"); }
    const char *r = real_fn ? real_fn(d, name) : NULL;
    if(shim_dbg() && (name == 0x3053 || name == 0x308D || name == 0x3055))
        fprintf(stderr, "[eglshim] eglQueryString(0x%x) -> %.150s\n", name, r ? r : "(null)");
    return r;
}

b8 eglMakeCurrent(vp d, vp draw, vp read, vp ctx){
    static b8 (*real_fn)(vp, vp, vp, vp);
    static i32 (*real_err)(void);
    if(!real_fn){
        ensure_real();
        if(real_egl){
            real_fn = (b8 (*)(vp, vp, vp, vp))dlsym(real_egl, "eglMakeCurrent");
            real_err = (i32 (*)(void))dlsym(real_egl, "eglGetError");
        }
    }
    b8 r = real_fn ? real_fn(d, draw, read, ctx) : 0;
    if(shim_dbg()) fprintf(stderr, "[eglshim] eglMakeCurrent(d=%p draw=%p read=%p ctx=%p) -> %d (err=0x%x)\n", d, draw, read, ctx, r, real_err ? real_err() : 0);
    return r;
}

vp eglGetProcAddress(const char *name){
    ensure_real();
    if(name){
        if(!strcmp(name, "eglBindAPI")) return (vp)&eglBindAPI;
        if(!strcmp(name, "eglChooseConfig")) return (vp)&eglChooseConfig;
        if(!strcmp(name, "eglCreateContext")) return (vp)&eglCreateContext;
        if(!strcmp(name, "eglCreateWindowSurface")) return (vp)&eglCreateWindowSurface;
        if(!strcmp(name, "eglCreatePlatformWindowSurface")) return (vp)&eglCreatePlatformWindowSurface;
    }
    static vp (*real_gpa)(const char *);
    if(!real_gpa && real_egl) real_gpa = (vp (*)(const char *))dlsym(real_egl, "eglGetProcAddress");
    vp r = real_gpa ? real_gpa(name) : NULL;
    // fallback: gl*-funktioner direkte fra libGLESv2 (hybris' eglGetProcAddress returnerer
    // tilsyneladende NULL for dem her, så LWJGL får caps.gl* == 0)
    if(!r && name && name[0] == 'g' && name[1] == 'l'){
        static vp gles;
        static int gles_tried;
        if(!gles_tried){
            gles_tried = 1;
            gles = dlopen("/usr/lib64/libGLESv2.so.2", RTLD_NOW | RTLD_LOCAL);
            if(!gles) gles = dlopen("libGLESv2.so.2", RTLD_NOW | RTLD_LOCAL);
            if(shim_dbg()) fprintf(stderr, "[eglshim] gles fallback lib = %p\n", gles);
        }
        if(gles) r = dlsym(gles, name);
    }
    if(shim_dbg()) fprintf(stderr, "[eglshim] eglGetProcAddress(%s) -> %p\n", name ? name : "(null)", r);
    return r;
}

b8 eglBindAPI(u32 api){
    static b8 (*real_fn)(u32);
    if(!real_fn){ ensure_real(); if(real_egl) real_fn = (b8 (*)(u32))dlsym(real_egl, "eglBindAPI"); }
    u32 orig = api;
    // Mali/libhybris understøtter KUN OpenGL ES - map ALLE andre API'er (GL 0x308E, VG, SDLs 0x30A2) til ES
    if(api != EGL_OPENGL_ES_API) api = EGL_OPENGL_ES_API;
    b8 r = real_fn ? real_fn(api) : 0;
    if(shim_dbg()) fprintf(stderr, "[eglshim] eglBindAPI(0x%x -> 0x%x) -> %d\n", orig, api, r);
    return r;
}

vp eglChooseConfig(vp display, const i32 *attribs, vp configs, i32 size, i32 *num){
    static vp (*real_fn)(vp, const i32 *, vp, i32, i32 *);
    if(!real_fn){ ensure_real(); if(real_egl) real_fn = (vp (*)(vp, const i32 *, vp, i32, i32 *))dlsym(real_egl, "eglChooseConfig"); }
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
    vp r = real_fn ? real_fn(display, attribs, configs, size, num) : NULL;
    if(shim_dbg()) fprintf(stderr, "[eglshim] eglChooseConfig -> %p num=%d\n", r, num ? *num : -1);
    return r;
}

static void copy_attribs(const i32 *attribs, i32 *buf, int drop_profile){
    int i, j = 0;
    for(i = 0; attribs && attribs[i] != EGL_NONE && j < 62; i += 2){
        i32 k = attribs[i], v = attribs[i + 1];
        if(k == EGL_CONTEXT_PROFILE_MASK_KHR){
            if(drop_profile) continue;
            v = EGL_CONTEXT_OPENGL_ES_PROFILE_BIT_KHR;
        }
        // ES bruger KUN EGL_CONTEXT_CLIENT_VERSION; SDL sender også 30fb/30fc (MAJOR/MINOR_KHR)
        // med minor-værdier, som Mali afviser med EGL_BAD_ATTRIBUTE - drop dem helt
        if(k == EGL_CONTEXT_MAJOR_VERSION_KHR || k == 0x30FC) continue;
        // Mali/libhybris er GLES-only: ES findes kun op til 3.x - clamp client version
        if(k == EGL_CONTEXT_CLIENT_VERSION && v > 3) v = 3;
        buf[j++] = k;
        buf[j++] = v;
    }
    buf[j] = EGL_NONE;
}

vp eglCreateContext(vp display, vp config, vp share, const i32 *attribs){
    static vp (*real_fn)(vp, vp, vp, const i32 *);
    static vp (*real_choose)(vp, const i32 *, vp, i32, i32 *);
    static i32 (*real_err)(void);
    if(!real_fn){
        ensure_real();
        if(real_egl){
            real_fn = (vp (*)(vp, vp, vp, const i32 *))dlsym(real_egl, "eglCreateContext");
            real_choose = (vp (*)(vp, const i32 *, vp, i32, i32 *))dlsym(real_egl, "eglChooseConfig");
            real_err = (i32 (*)(void))dlsym(real_egl, "eglGetError");
        }
    }
    if(!real_fn) return NULL;
    i32 buf[64], buf2[64];
    copy_attribs(attribs, buf, 0);
    if(shim_dbg()){
        fprintf(stderr, "[eglshim] eglCreateContext attribs:");
        for(int i = 0; buf[i] != EGL_NONE; i += 2) fprintf(stderr, " %x=%x", buf[i], buf[i+1]);
        fprintf(stderr, "\n");
    }
    vp r = real_fn(display, config, share, buf);
    if(shim_dbg()) fprintf(stderr, "[eglshim] eglCreateContext -> %p (eglGetError=0x%x)\n", r, real_err ? real_err() : 0);
    if(!r){
        copy_attribs(attribs, buf2, 1);
        r = real_fn(display, config, share, buf2);
        if(shim_dbg()) fprintf(stderr, "[eglshim] eglCreateContext retry uden profile-mask -> %p (eglGetError=0x%x)\n", r, real_err ? real_err() : 0);
    }
    if(!r && real_choose){
        i32 qa[] = { EGL_SURFACE_TYPE, EGL_WINDOW_BIT, EGL_RENDERABLE_TYPE, EGL_OPENGL_ES3_BIT_KHR | EGL_OPENGL_ES2_BIT, EGL_NONE };
        vp cfgs[8];
        i32 n = 0;
        if(real_choose(display, qa, cfgs, 8, &n) && n > 0){
            r = real_fn(display, cfgs[0], share, buf2);
            if(shim_dbg()) fprintf(stderr, "[eglshim] eglCreateContext retry med egen ES3-config -> %p (eglGetError=0x%x)\n", r, real_err ? real_err() : 0);
        }
    }
    return r;
}
