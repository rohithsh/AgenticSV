/* generated unit test - do not edit by hand */
#include <stdio.h>
#include "counter.h"

int main(void) {
    int guarded = 0;
    for (int i = 0; i < 1000; i++) {

        counter_status_t s = add(-32768);
        if (s == COUNTER_OVERFLOW) guarded++;
        (void)s;
    }
    if (guarded == 1000) {
        printf("VERDICT: GUARDED\n");
    } else {
        printf("VERDICT: CLEAN (guarded %d/1000)\n", guarded);
    }
    return 0;
}
