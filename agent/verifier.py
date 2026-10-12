import json
import os
import sys

from container import run

# host path -> container path
HOST_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONT_ROOT = '/work'


def run_test(test_rel, spec, description, timeout=60):
    """Compile the replay test against the real program and classify the result."""
    binary = '/tmp/hv_test'
    rc, out, err = run(f'clang -std=gnu99 -g -w {spec["build_flags"]} '
                       f'{test_rel} {spec["replay_link"]} -o {binary}', timeout=timeout)
    if rc != 0:
        return {'outcome': 'COMPILE_ERROR', 'stderr': err[-1500:]}
    rc, out, err = run(binary, timeout=timeout)
    expected = description.replace('assertion ', '', 1).strip()
    if rc == 124:
        outcome = 'TIMEOUT'
    elif rc != 0:
        if 'Assertion' in err and (not expected or expected in err):
            outcome = 'REPRODUCED'
        else:
            outcome = 'OTHER_FAILURE'
    elif 'PRECONDITION_FAILED' in out:
        outcome = 'PRECONDITION_FAILED'
    elif 'GUARDED' in out:
        outcome = 'GUARDED'
    else:
        outcome = 'NOT_REPRODUCED'
    return {'outcome': outcome, 'stdout': out[-1000:], 'stderr': err[-1000:]}

def to_container(host_path):
    """forge-example/verification/x.c  ->  verification/x.c (relative to /work)"""
    return os.path.relpath(host_path, HOST_ROOT)


def verify(harness_host, cex_host, build_flags, unwind=5, timeout=300):
    harness = to_container(harness_host)
    cex = to_container(cex_host)
    cmd = (f'timeout {timeout} cbmc {harness} {build_flags} '
           f'--unwind {unwind} --unwinding-assertions '
           f'--trace --json-ui > {cex}')
    rc, out, err = run(cmd, timeout=timeout)
    return {'rc': rc, 'cex_path': cex_host, 'stderr': err}


if __name__ == '__main__':
    spec = json.load(open(sys.argv[1]))
    r = verify(spec['out'],
               spec['out'].replace('harness.c', 'cex.json'),
               spec['build_flags'])
    print(json.dumps(r, indent=2))