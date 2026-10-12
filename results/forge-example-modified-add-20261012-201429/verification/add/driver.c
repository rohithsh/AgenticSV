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
