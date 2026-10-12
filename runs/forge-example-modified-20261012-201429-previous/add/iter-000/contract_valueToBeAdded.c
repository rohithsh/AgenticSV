/* generated contract check - do not edit by hand */
#include <limits.h>
#include <stdbool.h>
#include "../../../src/random/rng.c"
#include <assert.h>

short __VERIFIER_nondet_short(void);

int main(void) {
    short __cex_in_value = __VERIFIER_nondet_short();
    short value = __cex_in_value;
    short r = valueToBeAdded(value);
    assert(r >= -RANGE && r <= RANGE && (value >= 0 ? r >= 0 : 1));
    return 0;
}
