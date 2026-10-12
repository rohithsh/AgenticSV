/* generated SV-COMP harness - do not edit */
#include <stdbool.h>
#include "/work/forge-example-modified/includes/counter.h"
#include "/work/forge-example-modified/includes/rng.h"
#include "/work/forge-example-modified/src/common/types.h"
#include "../../../src/counter.c"

/* ---- generated: SV-COMP interface ---- */
extern void abort(void);
void reach_error(void) {}
/* every failing assert() in the project becomes a call to reach_error() */
void __assert_fail(const char *a, const char *f, unsigned int l, const char *fn) {
    reach_error(); abort();
}
void __VERIFIER_assume(int c) { if (!c) abort(); }
#define HV_GUARDED() ((void)0)
extern _Bool __VERIFIER_nondet_bool(void);
extern char __VERIFIER_nondet_char(void);
extern unsigned char __VERIFIER_nondet_uchar(void);
extern short __VERIFIER_nondet_short(void);
extern unsigned short __VERIFIER_nondet_ushort(void);
extern int __VERIFIER_nondet_int(void);
extern unsigned int __VERIFIER_nondet_uint(void);
extern long __VERIFIER_nondet_long(void);
extern unsigned long __VERIFIER_nondet_ulong(void);
extern long long __VERIFIER_nondet_longlong(void);
extern unsigned long long __VERIFIER_nondet_ulonglong(void);

short valueToBeAdded(short value) {
    short r = __VERIFIER_nondet_short();
    if (!(r >= -RANGE && r <= RANGE && (value >= 0 ? r >= 0 : 1))) abort();
    return r;
}

static void hv_driver(void) {
    /* Driver body: call add the way main.c does (fresh counter, one call). */
    global_counter.noi = 0;
    global_counter.cv  = 0;
    short val = __VERIFIER_nondet_short();
    counter_status_t status = add(val);
    (void)status;
}

int main(void) {
    hv_driver();
    return 0;
}
