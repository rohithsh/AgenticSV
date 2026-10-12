/* generated harness - do not edit */
#include <stdbool.h>
#include "/work/libuv-bug1/include/uv.h"
#include "../../../src/idna.c"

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

#define main hv_driver_main
#include "uv.h"

extern unsigned char __VERIFIER_nondet_uchar(void);
extern void __VERIFIER_assume(int);

int main(void) {
  char source[5];
  uint16_t target[2];
  size_t length;

  source[0] = (char) __VERIFIER_nondet_uchar();
  source[1] = (char) __VERIFIER_nondet_uchar();
  source[2] = (char) __VERIFIER_nondet_uchar();
  source[3] = (char) __VERIFIER_nondet_uchar();
  source[4] = '\0';

  __VERIFIER_assume((unsigned char) source[0] == 0xF0);
  __VERIFIER_assume((unsigned char) source[1] == 0x90);
  __VERIFIER_assume((unsigned char) source[2] == 0x80);
  __VERIFIER_assume((unsigned char) source[3] == 0x80);

  length = (size_t) uv_wtf8_length_as_utf16(source);
  uv_wtf8_to_utf16(source, target, length);
  return 0;
}

#undef main
static void hv_driver(void) { hv_driver_main(); }

int main(void) {
    hv_driver();
#ifdef HV_REACH
    __CPROVER_assert(0, "hv_reach");
#endif
    return 0;
}
