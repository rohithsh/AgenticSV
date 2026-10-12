/* generated replay test - do not edit */
#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
#include "/work/forge-example-modified/includes/counter.h"
#include "/work/forge-example-modified/includes/rng.h"

static long long __hv_vals[] = { -32768LL };
static int __hv_i = 0, __hv_len = 1, __hv_guarded = 0;
static long long __hv_next(void) { return __hv_i < __hv_len ? __hv_vals[__hv_i++] : 0; }
_Bool __VERIFIER_nondet_bool(void) { return (_Bool)__hv_next(); }
char __VERIFIER_nondet_char(void) { return (char)__hv_next(); }
unsigned char __VERIFIER_nondet_uchar(void) { return (unsigned char)__hv_next(); }
short __VERIFIER_nondet_short(void) { return (short)__hv_next(); }
unsigned short __VERIFIER_nondet_ushort(void) { return (unsigned short)__hv_next(); }
int __VERIFIER_nondet_int(void) { return (int)__hv_next(); }
unsigned int __VERIFIER_nondet_uint(void) { return (unsigned int)__hv_next(); }
long __VERIFIER_nondet_long(void) { return (long)__hv_next(); }
unsigned long __VERIFIER_nondet_ulong(void) { return (unsigned long)__hv_next(); }
long long __VERIFIER_nondet_longlong(void) { return (long long)__hv_next(); }
unsigned long long __VERIFIER_nondet_ulonglong(void) { return (unsigned long long)__hv_next(); }
void __VERIFIER_assume(int c) {
    if (!c) { printf("HV_RESULT: PRECONDITION_FAILED\n"); exit(0); }
}
#define HV_GUARDED() (__hv_guarded = 1)

#define main hv_driver_main
#include "counter.h"

short __VERIFIER_nondet_short(void);

int main(void) {
    short val = __VERIFIER_nondet_short();
    global_counter.noi = 0;
    global_counter.cv = 0;

    for (short i = 0; i < 10; i++) {
        counter_status_t status = add((short)(val - i));
        if (status == COUNTER_OVERFLOW) {
            break;
        }
    }
    return 0;
}

#undef main
static void hv_driver(void) { hv_driver_main(); }

int main(void) {
    hv_driver();
    printf(__hv_guarded ? "HV_RESULT: GUARDED\n" : "HV_RESULT: CLEAN\n");
    return 0;
}
