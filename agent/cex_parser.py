import json, sys

def to_int(binary):
    """Two's-complement bit string -> signed int."""
    v = int(binary, 2)
    return v - (1 << len(binary)) if binary[0] == '1' else v

def parse(path):
    """Read CBMC --json-ui output; return status and all failing properties."""
    msgs = json.load(open(path))
    status = next((m['cProverStatus'] for m in msgs if 'cProverStatus' in m), None)
    result = next((m['result'] for m in msgs if 'result' in m), [])

    failures = []
    for prop in result:
        if prop['status'] != 'FAILURE':
            continue
        values, seq = {}, {}
        for step in prop.get('trace', []):
            if step.get('stepType') != 'assignment':
                continue
            lhs, val = step.get('lhs', ''), step.get('value', {})
            if lhs.startswith('__hv_seq[') and 'binary' in val:
                seq[int(lhs[len('__hv_seq['):].rstrip(']').rstrip('l'))] = to_int(val['binary'])
            if val.get('data') is not None:
                values[lhs] = val['data']
        failures.append({
            'property': prop['property'],
            'description': prop['description'],
            'location': prop.get('sourceLocation', {}),
            'sequence': [seq[i] for i in sorted(seq)],
            'values': values,
        })
    return {'status': status, 'failures': failures}


def extract_inputs(failure, mocks):
    """The counterexample proper: harness inputs plus mock return values."""
    vals = failure['values']
    inputs = {k: v for k, v in vals.items() if k.startswith('__cex_')}
    returns = {}
    for m in mocks:
        prefix = f'return_value_{m}'
        for k, v in vals.items():
            if k == prefix or k.startswith(prefix + '$'):
                returns[k] = v
    return {'inputs': inputs, 'mock_returns': returns}


if __name__ == '__main__':
    path = sys.argv[1]
    mocks = sys.argv[2:]
    report = parse(path)
    print(f'status: {report["status"]}, failures: {len(report["failures"])}, '
          f'mocks: {mocks}', file=sys.stderr)
    for f in report['failures']:
        print(json.dumps({
            'property': f['property'],
            'description': f['description'],
            **extract_inputs(f, mocks),
        }, indent=2))