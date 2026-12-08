#!/usr/bin/env python3
"""Deterministic tools the agent calls inside the container. No LLM here."""
import argparse, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from container import run
from emitter import emit_harness, emit_svcomp
from verifier import verify, run_test
from cex_parser import parse, extract_inputs
from test_gen import emit_test
from contract_check import check, parse_params

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# --------------------------------------------------------------------------- texts

HELP = """Tools (python3 agent/hv.py ...):
  schema                         show the spec and driver format (read this first)
  run   SPEC DIR                 build harness, run CBMC, replay every violation on the real program
  check SPEC MOCK "RULE" DIR     test a mock rule against the real callee
  test  SPEC DIR v1 v2 ...       run the real program with your own input values, in driver order
                                 (optional: --expect "<assertion text>")

NEXT: explore the project, run `schema`, then write driver.c and spec.json in
<project>/verification/<target>/."""

SCHEMA = """Two files in <project>/verification/<target>/ (paths relative to the project):

spec.json
{
  "target": "<function to verify>",
  "target_file": "<.c file defining it>",
  "extra_sources": ["<other .c files whose functions the target needs for real>"],
  "headers": ["<project headers that declare what the driver uses>"],
  "build_flags": "<-I and -D flags from the build system>",
  "replay_link": "<what to link to build the REAL program: .c files, or a built
                  library plus flags, e.g. build/libfoo.a -lpthread>",
  "driver": "driver.c",
  "unwind": <loop bound, e.g. 5; at least the largest input size + 2>,
  "mocks": [{"name": "<callee>", "ret_type": "<type>", "params": "<C params WITH names>",
             "src": "<.c file defining the real callee>", "post": null}]
}

driver.c  -- a small C program with `int main(void)` that calls the target the way a
real caller would (you may also write just the body of main).
  - Unknown values: __VERIFIER_nondet_<t>() with t in
    bool char uchar short ushort int uint long ulong longlong ulonglong
  - Calling context (what real callers guarantee): __VERIFIER_assume(<condition>)
  - Optional: HV_GUARDED() where the target returns early without doing its work.
  - Keep inputs small (a few bytes/elements): every loop must fit in "unwind".
  - Look at existing callers and tests for the calling context.
  - Inputs MUST be unknown values (__VERIFIER_nondet_...). A fixed example input checks
    only that one input and proves nothing. Restrict inputs only with __VERIFIER_assume.
  - Functions with no code in the harness are treated as returning ANY value. If such
    a function matters for the result, include its file via "extra_sources" or mock it
  - Do not add assertions to the driver; only the project’s assertions are checked.

Example (target takes a string):
    int main(void) {
        char s[6];
        for (int i = 0; i < 5; i++) s[i] = __VERIFIER_nondet_char();
        s[5] = 0;
        long n = some_length_fn(s);
        __VERIFIER_assume(n > 0 && n <= 10);
        target(s, n);
        return 0;
    }

Mocks: only for callees defined in OTHER files than target_file. Mocks support only
number parameters and return values. Leave "mocks" empty if none are needed.

NEXT: write both files, then: run SPEC <project>/verification/<target>/iter-000"""

NEXT = {
    'VERIFIER_ERROR': 'NEXT: read the error above, fix the spec or driver, and run again in the same DIR.',
    'BOUND_TOO_SMALL': ('NEXT: a loop needs more iterations than "unwind" allows. Either increase '
                        '"unwind" (at least the largest input size + 2), or make the inputs in '
                        'the driver smaller (e.g. a few bytes instead of 64). Then run again.'),
    'VACUOUS': ('NEXT: the mock rules or __VERIFIER_assume conditions rule out EVERY execution, '
                'so this result proves nothing. Weaken them.'),
    'NO_VIOLATION_FOUND': 'NEXT: finish with: echo TASK_DONE NO_VIOLATION_FOUND <summary>',
    'REPRODUCED': 'NEXT: real bug. Finish with: echo TASK_DONE REPRODUCED <summary>',
    'GUARDED': 'NEXT: finish with: echo TASK_DONE GUARDED <summary>',
    'NOT_REPRODUCED': ('NEXT: false alarm (see MISMATCH above). Propose a rule for the mock '
                       'as a C expression over `r` and the parameters that excludes this '
                       'mismatch. A bound on r may not be enough; you may need to relate r '
                       'to the parameters. Avoid literal numbers; named limits like SHRT_MIN '
                       'and macros like RANGE are fine. Test it with `check`.'),
    'PRECONDITION_FAILED': ('NEXT: an __VERIFIER_assume in the driver is false on the real '
                            'program for these inputs, usually because a mock behaves differently '
                            'from the real function used in the driver. Fix the mock rule or the '
                            'driver, then run again.'),
    'OTHER_FAILURE': ('NEXT: the real program failed, but not at the reported assertion. '
                      'Inspect the stderr above; this may be a different real bug. Confirm with `test`.'),
    'COMPILE_ERROR': ('NEXT: the replay test did not compile. Check "headers" (they must declare '
                      'everything the driver uses) and "replay_link".'),
    'NO_UNKNOWN_INPUTS': ('NEXT: the driver uses no unknown values, so only ONE fixed input was '
                          'checked; this proves nothing. Make the inputs unknown with '
                          '__VERIFIER_nondet_<t>() and express the calling context with '
                          '__VERIFIER_assume(...), not by choosing a fixed example input.'),
    'VERIFIER_TIMEOUT': ('NEXT: CBMC did not finish in time. Make the inputs smaller (only as many '
                     'bytes/elements as needed), lower "unwind" to match, and if the project '
                     'has a switch that disables logging/tracing code (e.g. a *_DISABLE_VERBOSE* '
                     'define), add it to build_flags. Keep assertions enabled.'),
    'NO_ASSERTIONS': ('NEXT: no assertions from the project are active in this build, so nothing '
                      'was checked. They may be disabled by build settings (e.g. NDEBUG, or a '
                      'debug define the project needs). Use the same defines as the real build.'),
}

PRP = 'CHECK( init(main()), LTL(G ! call(reach_error())) )\n'

# --------------------------------------------------------------------------- paths & spec

def project_of(spec_path):
    """forge-example-modified/verification/add/spec.json -> forge-example-modified"""
    if '/verification/' not in spec_path:
        return ''
    return spec_path.split('/verification/')[0]


def fix_path(p, project):
    """Paths in the spec may be relative to the project; make them relative to /work."""
    if not project or not p or p.startswith(project + '/') or p.startswith('/'):
        return p
    return os.path.normpath(os.path.join(project, p))


def fix_tokens(s, project):
    """Fix file paths in a string of files and flags; leave flags like -lpthread alone."""
    if isinstance(s, list):
        s = ' '.join(s)
    return ' '.join(t if t.startswith('-') else fix_path(t, project) for t in (s or '').split())


def normalize(spec, project):
    s = dict(spec)
    s['target_file'] = fix_path(s['target_file'], project)
    s['replay_link'] = fix_tokens(s.get('replay_link', ''), project)
    s['build_flags'] = re.sub(r'-I\s*(\S+)',
                              lambda m: '-I ' + fix_path(m.group(1), project),
                              s.get('build_flags', ''))
    s['headers'] = [os.path.join(ROOT, fix_path(h, project)) for h in s.get('headers', [])]
    s['mocks'] = [dict(m, src=fix_path(m.get('src'), project)) for m in s.get('mocks', [])]
    s['extra_sources'] = [fix_path(p, project) for p in s.get('extra_sources', [])]
    return s


def load(spec_path, iterdir):
    project = project_of(spec_path)
    if not os.path.isfile(os.path.join(ROOT, spec_path)):
        print(f'ERROR: spec file not found: {spec_path} '
              f'(usage: run <project>/verification/<target>/spec.json <DIR>)')
        sys.exit(1)
    spec = normalize(json.load(open(os.path.join(ROOT, spec_path))), project)
    d = os.path.join(ROOT, iterdir)
    vdir = os.path.realpath(os.path.join(ROOT, project, 'verification'))
    if project and not os.path.realpath(d).startswith(vdir + os.sep):
        print(f'ERROR: DIR must be inside {project}/verification/, got {iterdir}')
        sys.exit(1)
    os.makedirs(d, exist_ok=True)
    return spec, d

def no_body_functions(cex_path):
    """Functions CBMC had no code for, i.e. treated as 'returns anything'."""
    try:
        msgs = json.load(open(cex_path))
    except Exception:
        return []
    names = set()
    for m in msgs:
        mm = re.search(r'no body for function (\S+)', m.get('messageText', ''))
        if mm and not mm.group(1).startswith(('__CPROVER', '__hv_')) \
                and mm.group(1) not in ('__VERIFIER_assume',) \
                and not mm.group(1).startswith('__VERIFIER_nondet_'):
            names.add(mm.group(1))
    return sorted(names)

def read_driver(a):
    raw = json.load(open(os.path.join(ROOT, a.spec)))
    return open(os.path.join(ROOT, os.path.dirname(a.spec), raw.get('driver', 'driver.c'))).read()


def save(d, name, result):
    open(os.path.join(d, name), 'w').write(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


def ledger_path(spec_path):
    return os.path.join(ROOT, os.path.dirname(spec_path), 'checked_rules.json')


def load_ledger(spec_path):
    p = ledger_path(spec_path)
    return json.load(open(p)) if os.path.exists(p) else {}


def mock_errors(spec):
    """Mocks of functions defined in the target file are not allowed."""
    src = open(os.path.join(ROOT, spec['target_file'])).read()
    errs = []
    for m in spec.get('mocks', []):
        if re.search(rf'^[^\n;(]*\b{re.escape(m["name"])}\s*\([^;]*\)\s*\{{', src, re.M):
            errs.append(f'ERROR: {m["name"]} is defined in the target file '
                        f'{spec["target_file"]}; it cannot be mocked. Remove it from '
                        '"mocks" (the real one is used).')
    return errs

# --------------------------------------------------------------------------- mismatch

def real_return(spec, mock, args, d):
    """Run the REAL callee on concrete arguments; return its result as a string."""
    names = [n for _, n in parse_params(mock.get('params', 'void'))]
    call_args = ', '.join(args.get(n, '0') for n in names)
    src = os.path.join(d, f'real_{mock["name"]}.c')
    open(src, 'w').write(
        f'#include <limits.h>\n#include <stdio.h>\n#include <stdbool.h>\n'
        f'#include "{os.path.join(ROOT, mock["src"])}"\n'
        f'int main(void) {{ printf("%lld\\n", (long long){mock["name"]}({call_args})); return 0; }}\n')
    rc, out, err = run(f'clang -std=gnu99 -w {spec["build_flags"]} '
                       f'{os.path.relpath(src, ROOT)} -o /tmp/real_call && /tmp/real_call')
    return out.strip() if rc == 0 else None


def explain_mismatch(spec, d):
    v = json.load(open(os.path.join(d, 'verify.json')))
    lines = []
    for f in v.get('failures', []):
        ins, rets = f['mock_calls']['inputs'], f['mock_calls']['mock_returns']
        for m in spec['mocks']:
            prefix = f'__cex_mockin_{m["name"]}_'
            args = {k[len(prefix):]: val for k, val in ins.items() if k.startswith(prefix)}
            mock_ret = rets.get(f'return_value_{m["name"]}')
            if mock_ret is None:
                continue
            real = real_return(spec, m, args, d)
            argstr = ', '.join(f'{k}={val}' for k, val in args.items())
            lines.append(f'MISMATCH: {m["name"]}({argstr}): mock returned {mock_ret}, '
                         f'real function returns {real}')
    return '\n'.join(lines)

# --------------------------------------------------------------------------- commands

def cmd_help(a):
    print(HELP)


def cmd_schema(a):
    print(SCHEMA)


def cmd_emit(a):
    spec, d = load(a.spec, a.iterdir)
    s = dict(spec, target_src=os.path.relpath(os.path.join(ROOT, spec['target_file']), d))
    path = os.path.join(d, 'harness.c')
    open(path, 'w').write(emit_harness(s, read_driver(a)))
    print(f'harness written: {os.path.relpath(path, ROOT)}')


def cmd_verify(a):
    spec, d = load(a.spec, a.iterdir)
    harness = os.path.join(d, 'harness.c')
    cex = os.path.join(d, 'cex.json')
    unwind = spec.get('unwind', 5)
    v = verify(harness, cex, spec['build_flags'], unwind=unwind)
    nb = no_body_functions(cex)

    if v['rc'] == 124:
        return save(d, 'verify.json', {'outcome': 'VERIFIER_TIMEOUT', 'no_body': nb})

    if v['rc'] == 0:
        # --- new: were any project assertions actually checked? ---
        msgs = json.load(open(cex))
        props = next((m['result'] for m in msgs if 'result' in m), [])
        asserts = [p for p in props
                   if '.assertion.' in p['property']
                   and not p['property'].startswith(('main.', 'hv_driver'))]
        if not asserts:
            return save(d, 'verify.json', {'outcome': 'NO_ASSERTIONS', 'no_body': nb})
        # --- end new ---

        reach = os.path.join(d, 'reach.json')
        verify(harness, reach, spec['build_flags'] + ' -DHV_REACH', unwind=unwind)
        hits = [f for f in parse(reach)['failures'] if f['description'] == 'hv_reach']
        if not hits:
            return save(d, 'verify.json', {'outcome': 'VACUOUS', 'no_body': nb})
        n_inputs = len(hits[0]['sequence'])
        if n_inputs == 0:
            return save(d, 'verify.json', {'outcome': 'NO_UNKNOWN_INPUTS', 'no_body': nb})
        return save(d, 'verify.json', {'outcome': 'NO_VIOLATION_FOUND',
                                       'unknown_inputs': n_inputs,
                                       'assertions_checked': len(asserts),
                                       'no_body': nb})

    if v['rc'] != 10:
        errors = ''
        try:
            msgs = json.load(open(cex))
            errors = '\n'.join(m['messageText'] for m in msgs if m.get('messageType') == 'ERROR')
        except Exception:
            pass
        return save(d, 'verify.json', {'outcome': 'VERIFIER_ERROR', 'rc': v['rc'],
                                       'errors': errors[-1500:] or v['stderr'][-1500:],
                                       'no_body': nb})

    report = parse(cex)
    unwinding = [f for f in report['failures'] if '.unwind.' in f['property']]
    if unwinding:
        return save(d, 'verify.json', {
            'outcome': 'BOUND_TOO_SMALL',
            'loops': [f'{f["property"]} at line {f["location"].get("line")}' for f in unwinding],
            'no_body': nb})

    mocks = [m['name'] for m in spec['mocks']]
    save(d, 'verify.json', {
        'outcome': 'VIOLATION',
        'failures': [{'property': f['property'],
                      'description': f['description'],
                      'line': f['location'].get('line'),
                      'inputs': f['sequence'],
                      'mock_calls': extract_inputs(f, mocks)}
                     for f in report['failures']],
        'no_body': nb})


def replay_one(spec, d, driver, sequence, description, name):
    test = os.path.join(d, f'{name}.c')
    open(test, 'w').write(emit_test(spec, driver, sequence))
    return run_test(os.path.relpath(test, ROOT), spec, description)


def cmd_replay(a):
    spec, d = load(a.spec, a.iterdir)
    driver = read_driver(a)
    v = json.load(open(os.path.join(d, 'verify.json')))
    results = []
    for i, f in enumerate(v.get('failures', [])):
        t = replay_one(spec, d, driver, f['inputs'], f['description'], f'test_{i}')
        results.append({'property': f['property'], 'inputs': f['inputs'], **t})
    order = ['REPRODUCED', 'OTHER_FAILURE', 'PRECONDITION_FAILED', 'GUARDED',
             'NOT_REPRODUCED', 'COMPILE_ERROR', 'TIMEOUT']
    overall = min((r['outcome'] for r in results), key=order.index) if results else 'NOT_REPRODUCED'
    save(d, 'replay.json', {'outcome': overall, 'per_failure': results})


def cmd_run(a):
    if re.search(r'\b(assert|__VERIFIER_assert|__CPROVER_assert)\s*\(', read_driver(a)):
        print('REFUSED: the driver must not contain assertions. Only the project\'s own '
              'assertions are checked. Remove them and run again.')
        return

    spec, d = load(a.spec, a.iterdir)
    errs = mock_errors(spec)
    if errs:
        print('\n'.join(errs))
        return

    raw = json.load(open(os.path.join(ROOT, a.spec)))
    ledger = load_ledger(a.spec)
    for m in raw.get('mocks', []):
        if m.get('post') and m['post'] not in ledger.get(m['name'], []):
            print(f'REFUSED: the rule for {m["name"]} has not passed `check`.\n'
                  f'NEXT: run check on "{m["post"]}" first, or set "post" to null.')
            return

    rules = {m['name']: m.get('post') for m in raw.get('mocks', [])}
    tried = ledger.get('_tried', [])
    for t in tried:
        if t['rules'] == rules:
            print(f'WARNING: these exact rules were already tried in {t["dir"]} '
                  f'with outcome {t["outcome"]}. Expect the same result.')

    cmd_emit(a)
    cmd_verify(a)
    outcome = json.load(open(os.path.join(d, 'verify.json')))['outcome']
    if outcome == 'VIOLATION':
        cmd_replay(a)
        outcome = json.load(open(os.path.join(d, 'replay.json')))['outcome']
    if outcome == 'NOT_REPRODUCED':
        nb = json.load(open(os.path.join(d, 'verify.json'))).get('no_body', [])
        if nb:
            print('NEXT: false alarm. These functions had NO code in the harness and were '
                  f'treated as returning anything: {", ".join(nb)}. For each one on the path, '
                  'either add its real source file to "extra_sources", or declare it as a mock '
                  'with a checked rule. Then run again.')

    ledger['_tried'] = tried + [{'dir': a.iterdir, 'rules': rules, 'outcome': outcome}]
    open(ledger_path(a.spec), 'w').write(json.dumps(ledger, indent=2))

    if outcome == 'NOT_REPRODUCED' and not spec['mocks']:
        print('NEXT: the violation does not happen on the real program, and there are no mocks. '
              'Check that the driver calls the target the way real callers do '
              '(use __VERIFIER_assume for their checks).')
    else:
        print(NEXT.get(outcome, f'NEXT: unexpected outcome {outcome}; finish with GAVE_UP.'))


def cmd_check(a):
    if '/' in a.mock:
        print('ERROR: usage: check SPEC MOCK_NAME "RULE" DIR  '
              '(example: check .../spec.json valueToBeAdded "r >= 0" .../iter-001)')
        return
    spec, d = load(a.spec, a.iterdir)
    errs = mock_errors(spec)
    if errs:
        print('\n'.join(errs))
        return
    mock = next((m for m in spec['mocks'] if m['name'] == a.mock), None)
    if mock is None:
        print(f'ERROR: no mock named {a.mock} in the spec.')
        return
    try:
        status, evidence = check(dict(mock, post=a.rule), spec, d)
    except ValueError as e:
        print(f'ERROR: {e}')
        return

    save(d, f'check_{a.mock}.json', {'rule': a.rule, 'outcome': status, 'evidence': evidence})
    if status == 'NOT_REFUTED':
        ledger = load_ledger(a.spec)
        ledger.setdefault(a.mock, []).append(a.rule)
        open(ledger_path(a.spec), 'w').write(json.dumps(ledger, indent=2))
        print('NEXT: put this exact rule in the spec as "post", then `run` with the next iter-00N DIR.')
    elif status == 'REFUTED':
        print('NEXT: the rule is FALSE for the real callee at the input above. '
              'Propose a WEAKER rule and check it.')
    else:
        print('NEXT: the rule could not be compiled. It must be a C boolean expression '
              'using `r` for the return value and the parameter names, e.g. "r >= 0".')

def cmd_export(a):
    """Write an SV-COMP task: harness.i (single file), harness.yml, unreach-call.prp."""
    spec, d = load(a.spec, a.iterdir)
    s = dict(spec, target_src=os.path.relpath(os.path.join(ROOT, spec['target_file']), d))
    src = os.path.join(d, 'harness_sv.c')
    out = os.path.join(d, 'harness.i')
    open(src, 'w').write(emit_svcomp(s, read_driver(a)))
    FLOAT_FIX = ('-D_Float128="long double" -D_Float64x="long double" '
                 '-D_Float64=double -D_Float32x=double -D_Float32=float -D_Float16=float')
    rc, o, e = run(f'gcc -E -P {FLOAT_FIX} {spec["build_flags"]} '
                   f'{os.path.relpath(src, ROOT)} -o {os.path.relpath(out, ROOT)}')
    if rc != 0:
        print(f'PREPROCESSING ERROR:\n{e[-1500:]}')
        return
    open(os.path.join(d, 'unreach-call.prp'), 'w').write(PRP)
    yml = ("format_version: '2.0'\n"
           "input_files: 'harness.i'\n"
           "properties:\n"
           "  - property_file: unreach-call.prp\n"
           + (f"    expected_verdict: {a.expect}\n" if a.expect else '')
           + "options:\n  language: C\n  data_model: LP64\n")
    open(os.path.join(d, 'harness.yml'), 'w').write(yml)
    print(f'SV-COMP task written to {os.path.relpath(d, ROOT)}: '
          'harness.i, harness.yml, unreach-call.prp')

    klee_out = os.path.join(d, 'harness_klee.i')
    run(f'clang -E -P -DHV_KLEE {spec["build_flags"]} '
        f'{os.path.relpath(src, ROOT)} -o {os.path.relpath(klee_out, ROOT)}')

def cmd_test(a):
    """Run the real program with an input sequence chosen by the agent."""
    spec, d = load(a.spec, a.iterdir)
    seq = [int(x, 0) for x in a.values]
    t = replay_one(spec, d, read_driver(a), seq, a.expect or '', 'test_manual')
    save(d, 'test_manual.json', {'inputs': seq, **t})
    print('NEXT: real bug confirmed. Finish with: echo TASK_DONE REPRODUCED <summary>'
          if t['outcome'] == 'REPRODUCED' else
          f'NEXT: outcome {t["outcome"]} with these inputs on the real program.')

# --------------------------------------------------------------------------- main

if __name__ == '__main__':
    p = argparse.ArgumentParser(prog='hv')
    sub = p.add_subparsers(required=True)

    for name, fn in [('help', cmd_help), ('schema', cmd_schema)]:
        sub.add_parser(name).set_defaults(fn=fn)

    for name, fn in [('emit', cmd_emit), ('verify', cmd_verify),
                     ('replay', cmd_replay), ('run', cmd_run)]:
        s = sub.add_parser(name)
        s.add_argument('spec')
        s.add_argument('iterdir')
        s.set_defaults(fn=fn)

    s = sub.add_parser('check')
    s.add_argument('spec'); s.add_argument('mock'); s.add_argument('rule'); s.add_argument('iterdir')
    s.set_defaults(fn=cmd_check)

    s = sub.add_parser('test')
    s.add_argument('spec'); s.add_argument('iterdir')
    s.add_argument('values', nargs='+', help='input values in the order the driver reads them')
    s.add_argument('--expect', default='', help='assertion text to look for, optional')
    s.set_defaults(fn=cmd_test)

    s = sub.add_parser('export')
    s.add_argument('spec'); s.add_argument('iterdir')
    s.add_argument('--expect', choices=['true', 'false'], default=None,
                   help='known answer: false = bug present, true = no bug')
    s.set_defaults(fn=cmd_export)

    a = p.parse_args()
    a.fn(a)