/* SWEEP-130: identify which syscalls the sandbox seccomp filter kills.
 * Wine >=10 needs several post-5.10-kernel syscalls; SIGSYS = blocked by
 * policy, ENOSYS = kernel too old, 0/neg-err = allowed.
 * Compile: gcc -o /tmp/seccomp_probe scripts/seccomp_probe.c */
#include <stdio.h>
#include <errno.h>
#include <signal.h>
#include <string.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <sys/prctl.h>
#include <sched.h>
#include <stdlib.h>

struct { long nr; const char* name; } P[] = {
    {449, "futex_waitv (wine fsync/esync)"},
    {293, "rseq (glibc 2.35+ registration)"},
    {435, "clone3"},
    {437, "openat2"},
    {439, "faccessat2"},
    {441, "epoll_pwait2"},
    {436, "close_range"},
    {443, "process_madvise"},
    {453, "map_shadow_stack (CET)"},
    {332, "statx"},
    {315, "getrandom"},
    {463, "getrandom v2"},
    {434, "pidfd_open"},
    {424, "pidfd_send_signal"},
    {257, "openat (baseline)"},
    {39, "getpid (baseline)"},
};

static int probe_one(long nr) {
    pid_t p = fork();
    if (p == 0) {
        prctl(PR_SET_PDEATHSIG, SIGKILL);
        alarm(1);
        errno = 0;
        long r = syscall(nr, NULL, 0, 0, NULL, 0); /* nonsense args on purpose */
        int e = errno;
        _exit(r == -1 && e ? 200 + (e & 0x3F) : 42); /* 42 = returned */
    }
    int st = 0;
    waitpid(p, &st, 0);
    if (WIFSIGNALED(st) && WTERMSIG(st) == SIGSYS) return -2;   /* BLOCKED */
    if (WIFSIGNALED(st)) return -3;                             /* other signal */
    int c = WEXITSTATUS(st);
    if (c == 42) return 0;                                      /* allowed */
    if (c >= 200) return -(c - 200);                            /* errno (neg) */
    return -4;
}

int main(void) {
    printf("kernel probe (SIGSYS=BLOCKED, ENOSYS=old-kernel, neg=other errno):\n");
    for (unsigned i = 0; i < sizeof(P)/sizeof(P[0]); i++) {
        int r = probe_one(P[i].nr);
        const char* v;
        if (r == -2) v = "SIGSYS-BLOCKED";
        else if (r == -3) v = "SIG(other)";
        else if (r == 0) v = "ALLOWED";
        else if (r == -1) v = "EPERM";
        else if (r == -38) v = "ENOSYS (kernel too old)";
        else { static char b[32]; snprintf(b, 32, "errno-%d", -r); v = b; }
        printf("%-4ld %-38s %s\n", P[i].nr, P[i].name, v);
    }
    return 0;
}
