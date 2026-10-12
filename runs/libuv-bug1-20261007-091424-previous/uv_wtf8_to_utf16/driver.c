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
