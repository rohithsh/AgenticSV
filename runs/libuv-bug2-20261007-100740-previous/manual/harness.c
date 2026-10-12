#include "../../src/idna.c"

char __VERIFIER_nondet_char(void);
void __CPROVER_assume(_Bool);

#define N 5                      /* max input bytes; 4 are enough for both bugs */

int main(void) {
    char src[N + 1];
    for (int i = 0; i < N; i++)
        src[i] = __VERIFIER_nondet_char();
    src[N] = '\0';

    /* calling context: callers compute the length first and check it */
    ssize_t len = uv_wtf8_length_as_utf16(src);
    __CPROVER_assume(len > 0 && len <= 2 * N);

    uint16_t buf[2 * N];
    uv_wtf8_to_utf16(src, buf, (size_t)len);
    return 0;
}