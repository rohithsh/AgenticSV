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
