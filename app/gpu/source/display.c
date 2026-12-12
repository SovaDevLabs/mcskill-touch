/* SPDX-License-Identifier: MIT
 * Route virglrenderer's offscreen display request to the libhybris EGL driver.
 * The dispatch variables are exported by libepoxy. Override them only in the
 * isolated renderer process, leaving the client's system libGL untouched.
 */
typedef void *EGLDisplay;
typedef void *EGLProc;
typedef unsigned int EGLenum;
typedef int EGLint;

extern void *dlopen(const char *name, int flags);
extern void *dlsym(void *handle, const char *name);
extern int strcmp(const char *a, const char *b);

enum {
    RTLD_NOW = 2,
    EGL_NONE = 0x3038,
    EGL_EXTENSIONS = 0x3055,
    EGL_PLATFORM_SURFACELESS_MESA = 0x31dd
};

static EGLProc egl_function(const char *name)
{
    static void *egl;
    if (!egl)
        egl = dlopen("libEGL.so.1", RTLD_NOW);
    return egl ? dlsym(egl, name) : 0;
}

static EGLDisplay platform_display(EGLenum platform, void *native, const EGLint *attrs)
{
    if (platform == EGL_PLATFORM_SURFACELESS_MESA && !native && (!attrs || *attrs == EGL_NONE)) {
        EGLDisplay (*get_default)(void *) = egl_function("eglGetDisplay");
        return get_default ? get_default(0) : 0;
    }
    EGLProc (*lookup)(const char *) = egl_function("eglGetProcAddress");
    EGLDisplay (*get_platform)(EGLenum, void *, const EGLint *) =
        lookup ? lookup("eglGetPlatformDisplayEXT") : 0;
    return get_platform ? get_platform(platform, native, attrs) : 0;
}

static EGLProc lookup(const char *name)
{
    if (!strcmp(name, "eglGetPlatformDisplayEXT"))
        return (EGLProc)&platform_display;
    EGLProc (*get_proc)(const char *) = egl_function("eglGetProcAddress");
    return get_proc ? get_proc(name) : 0;
}

static const char *query(EGLDisplay display, EGLint property)
{
    if (!display && property == EGL_EXTENSIONS)
        return "EGL_EXT_platform_base EGL_EXT_client_extensions";
    const char *(*egl_query)(EGLDisplay, EGLint) = egl_function("eglQueryString");
    return egl_query ? egl_query(display, property) : 0;
}

EGLProc (*epoxy_eglGetProcAddress)(const char *) = lookup;
const char *(*epoxy_eglQueryString)(EGLDisplay, EGLint) = query;
