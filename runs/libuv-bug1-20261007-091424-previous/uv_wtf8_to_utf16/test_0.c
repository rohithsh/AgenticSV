/* generated replay test - do not edit */
#include <stdio.h>
#include <stdbool.h>
#include <stdlib.h>
#include "/work/libuv-bug1/include/uv.h"

static long long __hv_vals[] = { 0LL, 0LL, 0LL, 0LL, 0LL };
static int __hv_i = 0, __hv_len = 5, __hv_guarded = 0;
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

int main(void) {
    #include <uv.h>
    #include <stdint.h>
    #include <stddef.h>
    
    char buf[64];
    uint16_t out[64];
    size_t i;
    for (i = 0; i < sizeof(buf); i++)
      buf[i] = (char)__VERIFIER_nondet_int();
    buf[sizeof(buf)-1] = '\0';
    ssize_t len = uv_wtf8_length_as_utf16(buf);
    if (len < 0) return 0;
    size_t n = (size_t)len;
    if (n > 64) return 0;
    uv_wtf8_to_utf16(buf, out, n);
    return 0;
    printf(__hv_guarded ? "HV_RESULT: GUARDED\n" : "HV_RESULT: CLEAN\n");
    return 0;
}
