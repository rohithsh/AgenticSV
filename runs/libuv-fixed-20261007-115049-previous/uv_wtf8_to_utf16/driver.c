#include <uv.h>
#include <stdint.h>
#include <stddef.h>

int main(void) {
  char input[16];
  uint16_t buf[32];
  size_t i;
  ssize_t len;

  for (i = 0; i < sizeof(input); i++)
    input[i] = (char)__VERIFIER_nondet_int();
  input[sizeof(input) - 1] = '\0';

  len = uv_wtf8_length_as_utf16(input);
  if (len < 0)
    return 0;
  if ((size_t)len > sizeof(buf))
    return 0;
  uv_wtf8_to_utf16(input, buf, (size_t)len);
  return 0;
}
