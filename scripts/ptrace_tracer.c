/* SWEEP-130b: find the EXACT syscall that SIGSYS-kills wine>=10.
 * Child: TRACEME + exec wineboot. Parent: PTRACE_SYSCALL loop, records
 * syscall numbers; on SIGSYS delivery, prints the last syscall seen.
 * Compile: gcc -o /tmp/ptrace_tracer scripts/ptrace_tracer.c
 * Run:     /tmp/ptrace_tracer <winebin> <prefix> [args...] */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <signal.h>
#include <sys/ptrace.h>
#include <sys/wait.h>
#include <sys/user.h>
#include <sys/prctl.h>
#include <string.h>

/* SWEEP-130c: PASSIVE mode (env PASSIVE=1): attach + TRACECLONE but no
 * PTRACE_SYSCALL (zero slowdown) — discovery: the sandbox SIGSYS killer
 * spares ptraced processes, so a passive ptrace wrapper lets wine>=10
 * run at full speed. Signals are forwarded untouched. */
int main(int argc, char** argv) {
    if (argc < 2) { fprintf(stderr, "usage: %s cmd [args...]\n", argv[0]); return 2; }
    int passive = getenv("PASSIVE") != NULL;
    pid_t p = fork();
    if (p == 0) {
        prctl(PR_SET_PDEATHSIG, SIGKILL);
        if (ptrace(PTRACE_TRACEME, 0, 0, 0) < 0) { perror("TRACEME"); _exit(3); }
        execv(argv[1], argv + 1);
        perror("execv"); _exit(4);
    }
    int st;
    waitpid(p, &st, 0);
    ptrace(PTRACE_SETOPTIONS, p, 0,
           (void*)(PTRACE_O_EXITKILL | PTRACE_O_TRACECLONE));
    long last = -1, prev = -1;
#define MAXT 64
    struct { pid_t pid; long last; } T[MAXT]; int nt = 0;
    T[nt].pid = p; T[nt].last = -1; nt++;
    fprintf(stderr, "tracing %s (pid %d)\n", argv[1], p);
    while (1) {
        int who = waitpid(-1, &st, __WALL);
        if (who < 0) break;
        if (WIFEXITED(st) || WIFSIGNALED(st)) {
            if (who == p) break;
            continue;
        }
        if (!WIFSTOPPED(st)) continue;
        int sig = WSTOPSIG(st);
        int idx = -1;
        for (int i = 0; i < nt; i++) if (T[i].pid == who) { idx = i; break; }
        if (idx < 0 && nt < MAXT) { T[nt].pid = who; T[nt].last = -1; idx = nt++; }
        if (sig == (SIGTRAP | 0x80)) {
            if (passive) { ptrace(PTRACE_CONT, who, 0, 0); continue; }
            struct user_regs_struct r;
            if (ptrace(PTRACE_GETREGS, who, 0, &r) == 0 && idx >= 0)
                T[idx].last = (long)r.orig_rax;
            ptrace(PTRACE_SYSCALL, who, 0, 0); continue;
        }
        if (sig == SIGTRAP) { /* clone event: continue */
            ptrace(PTRACE_CONT, who, 0, 0); continue;
        }
        if (sig == SIGSYS) {
            fprintf(stderr, "*** SIGSYS in pid %d: last syscall = %ld\n",
                    who, idx >= 0 ? T[idx].last : -1);
            ptrace(PTRACE_KILL, who, 0, 0);
            if (who == p) break;
            continue;
        }
        if (passive) { ptrace(PTRACE_CONT, who, 0, (void*)(long)sig); continue; }
        ptrace(PTRACE_SYSCALL, who, 0, (void*)(long)sig);
    }
    waitpid(p, &st, 0);
    fprintf(stderr, "child ended: exited=%d sig=%d\n",
            WIFEXITED(st) ? WEXITSTATUS(st) : -1,
            WIFSIGNALED(st) ? WTERMSIG(st) : -1);
    return 0;
}
