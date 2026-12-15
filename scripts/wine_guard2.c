/* SWEEP-132b: SIGSYS-swallowing guard — attach (post-exec) to every wine
 * process/thread, CONT with sig=0 on SIGSYS (swallow the kill), forward
 * other signals. No syscall stops = near full speed. Discovery chain:
 * wine>=10 dies by SIGSYS only when untraced; a tracer can suppress a
 * fatal signal it sees stopped. Polls /proc for new wine pids.
 * gcc -O2 -o /tmp/wine_guard2 scripts/wine_guard2.c */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <signal.h>
#include <dirent.h>
#include <string.h>
#include <ctype.h>
#include <sys/ptrace.h>
#include <sys/wait.h>
#include <sys/user.h>

#define MAXP 512
static pid_t P[MAXP]; static int NP = 0;
static int known(pid_t p) { for (int i = 0; i < NP; i++) if (P[i] == p) return 1; return 0; }
static void add(pid_t p) { if (NP < MAXP) P[NP++] = p; }

static int comm_is_wine(pid_t p) {
    char path[64], buf[128]; int n;
    snprintf(path, 64, "/proc/%d/comm", p);
    FILE* f = fopen(path, "r"); if (!f) return 0;
    n = (int)fread(buf, 1, 120, f); fclose(f);
    if (n <= 0) return 0; buf[n] = 0;
    return strstr(buf, "wine") != NULL;
}

int main(int argc, char** argv) {
    if (argc < 2) { fprintf(stderr, "usage: %s cmd [args...]\n", argv[0]); return 2; }
    pid_t p = fork();
    if (p == 0) {
        ptrace(PTRACE_TRACEME, 0, 0, 0);
        execv(argv[1], argv + 1); perror("execv"); _exit(4);
    }
    add(p);
    fprintf(stderr, "guard2 on pid %d\n", p);
    while (1) {
        /* discover + attach new wine pids */
        DIR* d = opendir("/proc");
        if (d) {
            struct dirent* e;
            while ((e = readdir(d)))
                if (e->d_name[0] >= '0' && e->d_name[0] <= '9') {
                    pid_t q = (pid_t)atoi(e->d_name);
                    if (!known(q) && comm_is_wine(q)) {
                        if (ptrace(PTRACE_ATTACH, q, 0, 0) == 0) add(q);
                        else waitpid(q, NULL, __WALL); /* attach async */
                    }
                }
            closedir(d);
        }
        /* reap stops: swallow SIGSYS, forward others */
        int st;
        pid_t w = waitpid(-1, &st, __WALL | WNOHANG);
        if (w > 0 && WIFSTOPPED(st)) {
            int sig = WSTOPSIG(st);
            int deliver = (sig == SIGSYS) ? 0 : sig; /* SWALLOW SIGSYS */
            if (sig == SIGTRAP || sig == SIGSTOP) deliver = 0;
            ptrace(PTRACE_CONT, w, 0, (void*)(long)deliver);
        } else if (w > 0 && (WIFEXITED(st) || WIFSIGNALED(st))) {
            if (w == p) { fprintf(stderr, "child ended sig=%d\n", WIFSIGNALED(st) ? WTERMSIG(st) : 0); break; }
        }
        usleep(8000);
    }
    return 0;
}
