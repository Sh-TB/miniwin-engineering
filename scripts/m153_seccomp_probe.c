/* M153: which syscalls does the sandbox seccomp filter KILL (SIGSYS)?
 * Wine 12 dies instantly with "Bad system call" (rc=159) under this
 * sandbox while Wine 9 runs fine. Probe every candidate syscall Wine
 * gained between 9.0 and 12.0 (kernel 5.10 lacks most of them -> an
 * ENOSYS/EFAULT *return* means the syscall is NOT in the allowlist but
 * is NOT killed; a SIGSYS death = the real blocker). */
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <errno.h>
#include <sys/wait.h>
#include <sys/syscall.h>

static const struct { long nr; const char* name; } probes[] = {
    {435, "clone3"}, {436, "close_range"}, {437, "openat2"},
    {439, "faccessat2"}, {440, "process_madvise"}, {441, "epoll_pwait2"},
    {442, "mount_setattr"}, {443, "quotactl_fd"}, {444, "landlock_create_ruleset"},
    {445, "landlock_add_rule"}, {446, "landlock_restrict_self"},
    {447, "memfd_secret"}, {448, "process_mrelease"},
    {449, "futex_waitv"}, {450, "set_mempolicy_home_node"}, {451, "cachestat"},
    {452, "fchmodat2"}, {453, "map_shadow_stack"},
    {454, "futex_wake"}, {455, "futex_wait"}, {456, "futex_requeue"},
    {458, "listmount"}, {459, "statmount"}, {460, "statx"}, {461, "rseq"},
    {462, "utimensat_time64"}, {463, "pselect6_time64"},
};

int main(void) {
    printf("probe: syscall N -> 'returned(rc)' = allowed (rc = 1+errno), 'SIGSYS' = KILLED\n");
    for (unsigned i = 0; i < sizeof(probes) / sizeof(probes[0]); i++) {
        long nr = probes[i].nr;
        pid_t p = fork();
        if (p == 0) {
            long r = 0;
            switch (nr) {
                case 435: r = syscall(435, NULL, 0); break;                       /* clone3(NULL) -> EFAULT */
                case 436: r = syscall(436, 1000, 2000, 0); break;                 /* close_range: empty fd range */
                case 437: r = syscall(437, -1, NULL, 0, 0, 0); break;             /* openat2 */
                case 439: r = syscall(439, -1, NULL, 0, 0); break;                /* faccessat2 */
                case 440: r = syscall(440, -1, NULL, 0, 0, 0); break;             /* process_madvise */
                case 441: r = syscall(441, -1, NULL, 0, NULL, 0); break;          /* epoll_pwait2 */
                case 442: r = syscall(442, -1, NULL, 0, NULL, 0); break;          /* mount_setattr */
                case 443: r = syscall(443, -1, 0, NULL); break;                   /* quotactl_fd */
                case 444: case 445: case 446: r = syscall(nr, NULL, 0, 0); break; /* landlock */
                case 447: r = syscall(447, 0); break;                             /* memfd_secret */
                case 448: r = syscall(448, -1, 0); break;                         /* process_mrelease */
                case 449: r = syscall(449, NULL, 0, 0, NULL, 0); break;           /* futex_waitv */
                case 450: r = syscall(450, -1, 0, 0); break;                      /* set_mempolicy_home_node */
                case 451: r = syscall(451, -1, NULL, 0, NULL, 0); break;          /* cachestat */
                case 452: r = syscall(452, -1, NULL, 0); break;                   /* fchmodat2 */
                case 453: r = syscall(453, 0, 0); break;                          /* map_shadow_stack */
                case 454: r = syscall(454, NULL, 0, 0); break;                    /* futex_wake */
                case 455: r = syscall(455, NULL, 0, 0, 0); break;                 /* futex_wait */
                case 456: r = syscall(456, NULL, NULL, 0, 0); break;              /* futex_requeue */
                case 458: r = syscall(458, NULL, NULL, 0); break;                 /* listmount */
                case 459: r = syscall(459, NULL, NULL, 0); break;                 /* statmount */
                case 460: r = syscall(460, -1, NULL, 0, 0); break;                /* statx (5.10 HAS it) */
                case 461: r = syscall(461, NULL, 0, 0); break;                    /* rseq (5.10 HAS it) */
                case 462: r = syscall(462, -1, NULL, 0, 0); break;                /* utimensat_time64 */
                case 463: r = syscall(463, -1, NULL, NULL, 0); break;             /* pselect6_time64 */
                default: r = 0;
            }
            _exit(1 + (errno & 0x7f)); /* call RETURNED -> allowed */
        }
        int st = 0; waitpid(p, &st, 0);
        if (WIFSIGNALED(st) && WTERMSIG(st) == 31)
            printf("%3ld %-26s KILLED (SIGSYS)\n", nr, probes[i].name);
        else if (WIFEXITED(st))
            printf("%3ld %-26s returned(e=%d)\n", nr, probes[i].name, WEXITSTATUS(st) - 1);
        else
            printf("%3ld %-26s other(sig=%d)\n", nr, probes[i].name,
                   WIFSIGNALED(st) ? WTERMSIG(st) : -1);
        fflush(stdout);
    }
    return 0;
}
