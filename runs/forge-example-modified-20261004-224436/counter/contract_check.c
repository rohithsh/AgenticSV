#include "../../src/random/rng.c"
#include <assert.h>

short __VERIFIER_nondet_short(void);

int main(void) {
    short v = __VERIFIER_nondet_short();
    short r = valueToBeAdded(v);
    assert(r >= -RANGE && r <= RANGE && (VAL_POS ? r >= 0 : 1));
    return 0;
}