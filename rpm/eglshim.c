#define _GNU_SOURCE
#include <dlfcn.h>

typedef void *EGLDisplayShim;
typedef void *EGLConfigShim;
typedef void *EGLContextShim;
typedef int EGLintShim;
typedef unsigned int EGLenumShim;
typedef unsigned char EGLBooleanShim;

#define SHIM_EGL_NONE 0x3038
#define SHIM_EGL_RENDERABLE_TYPE 0x3040
#define SHIM_EGL_OPENGL_BIT 0x0008
#define SHIM_EGL_OPENGL_ES2_BIT 0x0004
#define SHIM_EGL_OPENGL_ES3_BIT_KHR 0x0040
#define SHIM_EGL_OPENGL_API 0x308E
#define SHIM_EGL_OPENGL_ES_API 0x30A0
#define SHIM_EGL_CONTEXT_PROFILE_MASK_KHR 0x30FD
#define SHIM_EGL_CONTEXT_OPENGL_ES_PROFILE_BIT_KHR 0x0004

static EGLBooleanShim (*real_eglBindAPI)(EGLenumShim);
static EGLBooleanShim (*real_eglChooseConfig)(EGLDisplayShim, const EGLintShim *, EGLConfigShim *, EGLintShim, EGLintShim *);
static EGLContextShim (*real_eglCreateContext)(EGLDisplayShim, EGLConfigShim, EGLContextShim, const EGLintShim *);

EGLBooleanShim eglBindAPI(EGLenumShim api){
    if(!real_eglBindAPI) real_eglBindAPI = dlsym(RTLD_NEXT, "eglBindAPI");
    if(api == SHIM_EGL_OPENGL_API) api = SHIM_EGL_OPENGL_ES_API;
    return real_eglBindAPI(api);
}

EGLBooleanShim eglChooseConfig(EGLDisplayShim d, const EGLintShim *attribs, EGLConfigShim *configs, EGLintShim size, EGLintShim *num){
    if(!real_eglChooseConfig) real_eglChooseConfig = dlsym(RTLD_NEXT, "eglChooseConfig");
    EGLintShim buf[64];
    if(attribs){
        int i, j = 0;
        for(i = 0; attribs[i] != SHIM_EGL_NONE && j < 62; i += 2){
            buf[j++] = attribs[i];
            EGLintShim v = attribs[i + 1];
            if(attribs[i] == SHIM_EGL_RENDERABLE_TYPE && (v & SHIM_EGL_OPENGL_BIT))
                v = (v & ~SHIM_EGL_OPENGL_BIT) | SHIM_EGL_OPENGL_ES2_BIT | SHIM_EGL_OPENGL_ES3_BIT_KHR;
            buf[j++] = v;
        }
        buf[j] = SHIM_EGL_NONE;
        attribs = buf;
    }
    return real_eglChooseConfig(d, attribs, configs, size, num);
}

EGLContextShim eglCreateContext(EGLDisplayShim d, EGLConfigShim c, EGLContextShim share, const EGLintShim *attribs){
    if(!real_eglCreateContext) real_eglCreateContext = dlsym(RTLD_NEXT, "eglCreateContext");
    EGLintShim buf[64];
    if(attribs){
        int i, j = 0;
        for(i = 0; attribs[i] != SHIM_EGL_NONE && j < 62; i += 2){
            buf[j++] = attribs[i];
            EGLintShim v = attribs[i + 1];
            if(attribs[i] == SHIM_EGL_CONTEXT_PROFILE_MASK_KHR)
                v = SHIM_EGL_CONTEXT_OPENGL_ES_PROFILE_BIT_KHR;
            buf[j++] = v;
        }
        buf[j] = SHIM_EGL_NONE;
        attribs = buf;
    }
    return real_eglCreateContext(d, c, share, attribs);
}
