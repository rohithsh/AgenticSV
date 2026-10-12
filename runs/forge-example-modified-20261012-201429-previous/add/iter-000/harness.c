/* generated harness - do not edit */
#include <stdbool.h>
#include "/work/forge-example-modified/includes/counter.h"
#include "/work/forge-example-modified/includes/rng.h"
#include "/work/forge-example-modified/src/common/types.h"
#include "../../../src/counter.c"

#include <stdbool.h>
/* ---- generated: input recording ---- */
#define HV_MAX 1024
long long __hv_seq[HV_MAX];
int __hv_n = 0;
void __CPROVER_assume(_Bool);
void __VERIFIER_assume(int c) { __CPROVER_assume(c); }
#define HV_GUARDED() ((void)0)
_Bool __hv_raw_bool(void);
_Bool __VERIFIER_nondet_bool(void) { _Bool v = __hv_raw_bool(); __hv_seq[__hv_n++] = (long long)v; return v; }
char __hv_raw_char(void);
char __VERIFIER_nondet_char(void) { char v = __hv_raw_char(); __hv_seq[__hv_n++] = (long long)v; return v; }
unsigned char __hv_raw_uchar(void);
unsigned char __VERIFIER_nondet_uchar(void) { unsigned char v = __hv_raw_uchar(); __hv_seq[__hv_n++] = (long long)v; return v; }
short __hv_raw_short(void);
short __VERIFIER_nondet_short(void) { short v = __hv_raw_short(); __hv_seq[__hv_n++] = (long long)v; return v; }
unsigned short __hv_raw_ushort(void);
unsigned short __VERIFIER_nondet_ushort(void) { unsigned short v = __hv_raw_ushort(); __hv_seq[__hv_n++] = (long long)v; return v; }
int __hv_raw_int(void);
int __VERIFIER_nondet_int(void) { int v = __hv_raw_int(); __hv_seq[__hv_n++] = (long long)v; return v; }
unsigned int __hv_raw_uint(void);
unsigned int __VERIFIER_nondet_uint(void) { unsigned int v = __hv_raw_uint(); __hv_seq[__hv_n++] = (long long)v; return v; }
long __hv_raw_long(void);
long __VERIFIER_nondet_long(void) { long v = __hv_raw_long(); __hv_seq[__hv_n++] = (long long)v; return v; }
unsigned long __hv_raw_ulong(void);
unsigned long __VERIFIER_nondet_ulong(void) { unsigned long v = __hv_raw_ulong(); __hv_seq[__hv_n++] = (long long)v; return v; }
long long __hv_raw_longlong(void);
long long __VERIFIER_nondet_longlong(void) { long long v = __hv_raw_longlong(); __hv_seq[__hv_n++] = (long long)v; return v; }
unsigned long long __hv_raw_ulonglong(void);
unsigned long long __VERIFIER_nondet_ulonglong(void) { unsigned long long v = __hv_raw_ulonglong(); __hv_seq[__hv_n++] = (long long)v; return v; }

short valueToBeAdded(short value) {
    short __cex_mockin_valueToBeAdded_value = value;
    short r = __hv_raw_short();
    __CPROVER_assume(r >= -RANGE && r <= RANGE && (value >= 0 ? r >= 0 : 1));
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
#ifdef HV_REACH
    __CPROVER_assert(0, "hv_reach");
#endif
    return 0;
}
