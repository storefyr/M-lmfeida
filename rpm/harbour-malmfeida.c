/* Málmfeida launcher - skal være en rigtig ELF-binær, fordi sailjail på
 * Sailfish OS nægter at sandbox'e shell-scripts ("is not elf binary").
 * Gør det samme som det tidligere shell-script:
 *  - sætter miljøvariabler (Wayland/EGL/libhybris + EGL-shim via LD_PRELOAD)
 *  - ulimit -c 0 (ingen core dumps i hjemmemappen)
 *  - kører JRE'en i egen session (setsid); ved SIGTERM/SIGINT/SIGHUP dræbes
 *    java med SIGKILL, så JVM's exit-handlers (libhybris' ServerWaylandBuffer-
 *    dtor crasher ved pæn nedlukning) aldrig kører
 *  - spejler al output til både stdout og ~/.local/share/malmfeida/launch.log
 */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <signal.h>
#include <time.h>
#include <sys/wait.h>
#include <sys/stat.h>
#include <sys/resource.h>

#define DIR "/usr/share/harbour-malmfeida"
#define ENV(k) (getenv(k) ? getenv(k) : "")

static pid_t child = -1;

static void on_signal(int sig)
{
    if (child > 0)
        kill(child, SIGKILL);
    _exit(128 + sig);
}

static void write_all(int fd, const char *buf, ssize_t len)
{
    ssize_t off = 0;
    while (off < len) {
        ssize_t w = write(fd, buf + off, len - off);
        if (w <= 0)
            break;
        off += w;
    }
}

int main(int argc, char **argv)
{
    const char *home = getenv("HOME");
    if (!home || !*home)
        home = "/home/defaultuser";

    char datadir[512], logpath[600];
    snprintf(datadir, sizeof(datadir), "%s/.local/share/malmfeida", home);
    mkdir(datadir, 0755);
    snprintf(logpath, sizeof(logpath), "%s/launch.log", datadir);

    if (!getenv("SDL_VIDEODRIVER"))     setenv("SDL_VIDEODRIVER", "wayland", 1);
    if (!getenv("SDL_AUDIODRIVER"))     setenv("SDL_AUDIODRIVER", "pulseaudio", 1);
    if (!getenv("EGL_PLATFORM"))        setenv("EGL_PLATFORM", "wayland", 1);
    setenv("SDL_VIDEO_WAYLAND_ALLOW_EGL", "1", 1);
    setenv("MINDUSTRY_FORCE_WAYLAND", "1", 1);
    setenv("MINDUSTRY_DATA_DIR", datadir, 1);

    /* Software-GL (Mesa llvmpipe) is the default render path: the Mali/libhybris
     * EGL stack SIGSEGVs in eglCreateWindowSurface on this device, so SDL instead
     * gets a pure-CPU GL context from the private bundle (malmfeida-softgl),
     * presented via wl_shm on Wayland — the Mali driver is never loaded.
     * MALMFEIDA_SOFTGL=0 forces the old shim path against libhybris GLES. */
    char softgllib[600], egllib[640], gllib[640], drilib[640], lp[1200];
    snprintf(softgllib, sizeof(softgllib), "%s/softgl/lib", DIR);
    snprintf(egllib, sizeof(egllib), "%s/libEGL.so.1", softgllib);
    snprintf(gllib, sizeof(gllib), "%s/libGL.so.1", softgllib);
    if (access(gllib, F_OK) != 0)
        snprintf(gllib, sizeof(gllib), "%s/libGLESv2.so.2", softgllib); /* SFOS targets have no mesa libGL */
    snprintf(drilib, sizeof(drilib), "%s/dri", softgllib);
    const char *sg = getenv("MALMFEIDA_SOFTGL");
    int use_softgl = !(sg && strcmp(sg, "0") == 0) && access(egllib, F_OK) == 0;
    if (use_softgl) {
        snprintf(lp, sizeof(lp), "%s%s%s", softgllib,
                 getenv("LD_LIBRARY_PATH") ? ":" : "", ENV("LD_LIBRARY_PATH"));
        setenv("LD_LIBRARY_PATH", lp, 1);
        setenv("SDL_EGL_LIBRARY", egllib, 1);
        setenv("SDL_OPENGL_LIBRARY", gllib, 1); /* desktop GL (libGL) or GLES2 via llvmpipe */
        setenv("LIBGL_ALWAYS_SOFTWARE", "1", 1);
        setenv("GALLIUM_DRIVER", "llvmpipe", 1);
        setenv("MESA_LOADER_DRIVER_OVERRIDE", "swrast", 1);
        if (access(drilib, F_OK) == 0)
            setenv("LIBGL_DRIVERS_PATH", drilib, 1);
        fprintf(stderr, "[malmfeida] software-GL (llvmpipe) active: %s\n", softgllib);
    } else {
        if (!getenv("HYBRIS_EGLPLATFORM"))  setenv("HYBRIS_EGLPLATFORM", "wayland", 1);
        /* SDL3-variabler (bruges hvis vi går tilbage til BE-build): harmløse under SDL2 */
        setenv("SDL_VIDEO_FORCE_EGL", "1", 1);
        setenv("SDL_OPENGL_ES_DRIVER", "1", 1);
        setenv("SDL_EGL_LIBRARY", DIR "/libeglshim.so", 1);

        /* libglshim (libGL.so.1 -> GLES) først, så libeglshim (libEGL.so.1);
         * begge har samme soname som deres mål, så dlopen også rammer dem */
        char preload[1024];
        snprintf(preload, sizeof(preload), "%s/libglshim.so:%s/libeglshim.so%s%s", DIR, DIR,
                 getenv("LD_PRELOAD") ? ":" : "", ENV("LD_PRELOAD"));
        setenv("LD_PRELOAD", preload, 1);

        if (access("/usr/lib64/libGLESv2.so.2", F_OK) == 0)
            setenv("SDL_OPENGL_LIBRARY", "/usr/lib64/libGLESv2.so.2", 1);
        else if (access("/usr/lib/libGLESv2.so.2", F_OK) == 0)
            setenv("SDL_OPENGL_LIBRARY", "/usr/lib/libGLESv2.so.2", 1);
        fprintf(stderr, "[malmfeida] softgl bundle not found — falling back to libhybris shims (MALMFEIDA_SOFTGL=0 forces this)\n");
    }

    struct rlimit rl = {0, 0};
    setrlimit(RLIMIT_CORE, &rl);

    signal(SIGTERM, on_signal);
    signal(SIGINT, on_signal);
    signal(SIGHUP, on_signal);

    int pipefd[2];
    if (pipe(pipefd) != 0) {
        perror("pipe");
        return 1;
    }

    pid_t pid = fork();
    if (pid < 0) {
        perror("fork");
        return 1;
    }
    if (pid == 0) {
        setsid();
        close(pipefd[0]);
        dup2(pipefd[1], STDOUT_FILENO);
        dup2(pipefd[1], STDERR_FILENO);
        if (pipefd[1] > STDERR_FILENO)
            close(pipefd[1]);

        char errfile[640], libpath[600];
        snprintf(errfile, sizeof(errfile), "-XX:ErrorFile=%s/hs_err_pid%%p.log", datadir);
        /* java.library.path=$DIR: libSDL2.so-symlinket dér gör at arc loader
         * systemets aarch64 SDL2 i stedet for den bundne x64 libSDL2.so */
        snprintf(libpath, sizeof(libpath), "-Djava.library.path=%s", DIR);

        char *jargs[20];
        int n = 0;
        jargs[n++] = (char *)DIR "/jre/bin/java";
        jargs[n++] = (char *)"-Djava.awt.headless=true";
        jargs[n++] = libpath;
        jargs[n++] = errfile;
        jargs[n++] = (char *)"-jar";
        jargs[n++] = (char *)DIR "/Mindustry.jar";
        for (int i = 1; i < argc && n < 19; i++)
            jargs[n++] = argv[i];
        jargs[n] = NULL;
        execv(jargs[0], jargs);
        perror("execv");
        _exit(127);
    }
    child = pid;
    close(pipefd[1]);

    int logfd = open(logpath, O_WRONLY | O_CREAT | O_APPEND, 0644);

    char hdr[1024];
    time_t t = time(NULL);
    int hl = snprintf(hdr, sizeof(hdr),
                      "=== %sWAYLAND_DISPLAY=%s XDG_RUNTIME_DIR=%s DISPLAY=%s EGL_PLATFORM=%s\n",
                      ctime(&t), ENV("WAYLAND_DISPLAY"), ENV("XDG_RUNTIME_DIR"),
                      ENV("DISPLAY"), ENV("EGL_PLATFORM"));
    write_all(STDOUT_FILENO, hdr, hl);
    if (logfd >= 0)
        write_all(logfd, hdr, hl);

    char buf[8192];
    ssize_t r;
    while ((r = read(pipefd[0], buf, sizeof(buf))) > 0) {
        write_all(STDOUT_FILENO, buf, r);
        if (logfd >= 0)
            write_all(logfd, buf, r);
    }
    close(pipefd[0]);

    int status = 0;
    waitpid(pid, &status, 0);
    int code = WIFEXITED(status) ? WEXITSTATUS(status) : 128 + WTERMSIG(status);
    char tail[64];
    int tl = snprintf(tail, sizeof(tail), "java exit=%d\n", code);
    write_all(STDOUT_FILENO, tail, tl);
    if (logfd >= 0) {
        write_all(logfd, tail, tl);
        close(logfd);
    }
    return code == 0 ? 0 : 1;
}
