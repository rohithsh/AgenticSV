import json
import os
from container import run
from cex_parser import parse
from emitter import NONDET_TYPES, TYPE_ALIASES, raw_name

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TEMPLATE = '''/* generated contract check - do not edit by hand */
#include <limits.h>
#include <stdbool.h>
#include "{callee_src}"
#include <assert.h>

{nondet_decls}

int main(void) {{
{arg_havoc}
    {ret_type} r = {name}({args});
    assert({post});
    return 0;
}}
'''

SUPPORTED = set(NONDET_TYPES.values()) | set(TYPE_ALIASES)

def parse_params(params):
    """'short value, int n' -> [('short','value'), ('int','n')]"""
    if params.strip() == 'void':
        return []
    out = []
    for p in params.split(','):
        ptype, pname = p.strip().rsplit(' ', 1)
        out.append((ptype.strip(), pname.strip().lstrip('*')))
    return out

def emit_check(mock, out_dir):
    ps = parse_params(mock.get('params', 'void'))
    for t, n in ps:
        if '*' in t or t.strip() not in SUPPORTED:
            raise ValueError(f'check supports only number parameters; '
                             f'{mock["name"]} has parameter "{t} {n}"')
    used = {raw_name(t) for t, _ in ps}
    decls = '\n'.join(f'{NONDET_TYPES[n]} __VERIFIER_nondet_{n}(void);' for n in sorted(used))

    havoc = []
    for t, n in ps:
        havoc.append(f'    {t} __cex_in_{n} = __VERIFIER_nondet_{raw_name(t)}();')
        havoc.append(f'    {t} {n} = __cex_in_{n};')

    rel_src = os.path.relpath(os.path.join(ROOT, mock['src']), out_dir)
    return TEMPLATE.format(callee_src=rel_src, nondet_decls=decls,
                           arg_havoc='\n'.join(havoc),
                           ret_type=mock['ret_type'], name=mock['name'],
                           args=', '.join(n for _, n in ps), post=mock['post'])


def check(mock, spec, out_dir, unwind=5):
    """Returns ('PROVED', None) or ('REFUTED', counterexample) or ('ERROR', msg)."""
    os.makedirs(out_dir, exist_ok=True)
    src_path = os.path.join(out_dir, f'contract_{mock["name"]}.c')
    open(src_path, 'w').write(emit_check(mock, out_dir))

    rel = os.path.relpath(src_path, ROOT)
    json_rel = rel.replace('.c', '_cex.json')
    cmd = (f'cbmc {rel} {spec["build_flags"]} --unwind {unwind} '
           f'--unwinding-assertions --trace --json-ui > {json_rel}')
    rc, out, err = run(cmd)

    if rc not in (0, 10):
        errors = ''
        try:
            msgs = json.load(open(os.path.join(ROOT, json_rel)))
            errors = '\n'.join(m['messageText'] for m in msgs
                               if m.get('messageType') == 'ERROR')
        except Exception:
            pass
        return 'ERROR', (errors or err or out)[:1000]

    if rc == 0:
        return 'NOT_REFUTED', None

    report = parse(os.path.join(ROOT, json_rel))
    if not report['failures']:
        return 'ERROR', f'internal: CBMC rc={rc} but no failing property found'
    vals = report['failures'][0]['values']
    evidence = {k[len('__cex_in_'):]: v for k, v in vals.items()
                if k.startswith('__cex_in_')}
    evidence['r'] = vals.get('r')
    return 'REFUTED', evidence