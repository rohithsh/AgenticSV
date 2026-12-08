"""Builds the CBMC harness"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# SV-COMP names -> C types
NONDET_TYPES = {
    'bool': '_Bool', 'char': 'char', 'uchar': 'unsigned char',
    'short': 'short', 'ushort': 'unsigned short',
    'int': 'int', 'uint': 'unsigned int',
    'long': 'long', 'ulong': 'unsigned long',
    'longlong': 'long long', 'ulonglong': 'unsigned long long',
}

TYPE_ALIASES = {
    'size_t': 'ulong', 'ssize_t': 'long',
    'int8_t': 'char', 'uint8_t': 'uchar', 'int16_t': 'short', 'uint16_t': 'ushort',
    'int32_t': 'int', 'uint32_t': 'uint', 'int64_t': 'long', 'uint64_t': 'ulong',
}

def raw_name(ctype):
    """'short' -> 'short', 'unsigned short' -> 'ushort', 'size_t' -> 'ulong'"""
    c = ctype.strip()
    if c in TYPE_ALIASES:
        return TYPE_ALIASES[c]
    for n, t in NONDET_TYPES.items():
        if t == c:
            return n
    raise ValueError(f'unsupported type: {ctype} (only number types are supported)')

def driver_block(driver):
    """Wrap the agent's driver as hv_driver(); accepts a full program or a body."""
    if re.search(r'\bint\s+main\s*\(', driver):
        return (f'\n#define main hv_driver_main\n{driver}\n#undef main\n'
                f'static void hv_driver(void) {{ hv_driver_main(); }}\n')
    body = '\n'.join('    ' + l for l in driver.strip().splitlines())
    return f'\nstatic void hv_driver(void) {{\n{body}\n}}\n'

def header_lines(spec):
    return '\n'.join(f'#include "{h}"' for h in spec.get('headers', []))

PREAMBLE = '''
#include <stdbool.h>
/* ---- generated: input recording ---- */
#define HV_MAX 1024
long long __hv_seq[HV_MAX];
int __hv_n = 0;
void __CPROVER_assume(_Bool);
void __VERIFIER_assume(int c) { __CPROVER_assume(c); }
#define HV_GUARDED() ((void)0)
'''


def nondet_defs():
    """__VERIFIER_nondet_<t>() records each value; __hv_raw_<t>() is the unknown source."""
    out = []
    for n, t in NONDET_TYPES.items():
        out.append(f'{t} __hv_raw_{n}(void);')
        out.append(f'{t} __VERIFIER_nondet_{n}(void) {{ {t} v = __hv_raw_{n}(); '
                   f'__hv_seq[__hv_n++] = (long long)v; return v; }}')
    return '\n'.join(out) + '\n'


def raw_name(ctype):
    """'short' -> 'short', 'unsigned short' -> 'ushort'"""
    for n, t in NONDET_TYPES.items():
        if t == ctype.strip():
            return n
    raise ValueError(f'unsupported mock return type: {ctype}')


def emit_mock(m):
    from contract_check import parse_params
    record = ''.join(f'    {t} __cex_mockin_{m["name"]}_{n} = {n};\n'
                     for t, n in parse_params(m.get('params', 'void')))
    assume = f'    __CPROVER_assume({m["post"]});\n' if m.get('post') else ''
    return (f'\n{m["ret_type"]} {m["name"]}({m.get("params", "void")}) {{\n'
            f'{record}'
            f'    {m["ret_type"]} r = __hv_raw_{raw_name(m["ret_type"])}();\n'
            f'{assume}'
            f'    return r;\n}}\n')


def emit_harness(spec, driver):
    return (f'/* generated harness - do not edit */\n'
            f'#include <stdbool.h>\n'
            f'{header_lines(spec)}\n'
            f'#include "{spec["target_src"]}"\n'
            + ''.join(f'#include "{os.path.join(ROOT, p)}"\n' for p in spec.get('extra_sources', []))
            + PREAMBLE + nondet_defs()
            + ''.join(emit_mock(m) for m in spec.get('mocks', []))
            + driver_block(driver)
            + '\nint main(void) {\n    hv_driver();\n'
              '#ifdef HV_REACH\n    __CPROVER_assert(0, "hv_reach");\n#endif\n'
              '    return 0;\n}\n')

SV_PREAMBLE = '''
/* ---- generated: verifier interface ---- */
extern void abort(void);
#ifdef HV_KLEE
void klee_silent_exit(int);
void klee_report_error(const char *f, int l, const char *msg, const char *suffix);
void reach_error(void) { klee_report_error(__FILE__, __LINE__, "reach_error", "assert"); }
void __VERIFIER_assume(int c) { if (!c) klee_silent_exit(0); }
#else
void reach_error(void) {}
void __VERIFIER_assume(int c) { if (!c) abort(); }
#endif
/* every failing assert() in the project becomes a call to reach_error() */
void __assert_fail(const char *a, const char *f, unsigned int l, const char *fn) {
    reach_error(); abort();
}
#define HV_GUARDED() ((void)0)
'''


def emit_mock_sv(m):
    n = raw_name(m['ret_type'])
    cond = f'    __VERIFIER_assume({m["post"]});\n' if m.get('post') else ''
    return (f'\n{m["ret_type"]} {m["name"]}({m.get("params", "void")}) {{\n'
            f'    {m["ret_type"]} r = __VERIFIER_nondet_{n}();\n'
            f'{cond}'
            f'    return r;\n}}\n')


def emit_svcomp(spec, driver):
    decls = '\n'.join(f'extern {t} __VERIFIER_nondet_{n}(void);'
                      for n, t in NONDET_TYPES.items())
    return (f'/* generated SV-COMP harness - do not edit */\n'
            f'#include <stdbool.h>\n'
            f'{header_lines(spec)}\n'
            f'#include "{spec["target_src"]}"\n'
            + ''.join(f'#include "{os.path.join(ROOT, p)}"\n'
                      for p in spec.get('extra_sources', []))
            + SV_PREAMBLE + decls + '\n'
            + ''.join(emit_mock_sv(m) for m in spec.get('mocks', []))
            + driver_block(driver)
            + '\nint main(void) {\n    hv_driver();\n    return 0;\n}\n')