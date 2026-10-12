from emitter import NONDET_TYPES, header_lines, driver_block

TEMPLATE = '''/* generated replay test - do not edit */
#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
{headers}

static long long __hv_vals[] = {{ {values} }};
static int __hv_i = 0, __hv_len = {n}, __hv_guarded = 0;
static long long __hv_next(void) {{ return __hv_i < __hv_len ? __hv_vals[__hv_i++] : 0; }}
{nondet_defs}
void __VERIFIER_assume(int c) {{
    if (!c) {{ printf("HV_RESULT: PRECONDITION_FAILED\\n"); exit(0); }}
}}
#define HV_GUARDED() (__hv_guarded = 1)
{driver}
int main(void) {{
    hv_driver();
    printf(__hv_guarded ? "HV_RESULT: GUARDED\\n" : "HV_RESULT: CLEAN\\n");
    return 0;
}}
'''


def emit_test(spec, driver, sequence):
    defs = '\n'.join(f'{t} __VERIFIER_nondet_{n}(void) {{ return ({t})__hv_next(); }}'
                     for n, t in NONDET_TYPES.items())
    return TEMPLATE.format(headers=header_lines(spec),
                           values=', '.join(f'{v}LL' for v in sequence) or '0',
                           n=len(sequence), nondet_defs=defs,
                           driver=driver_block(driver))