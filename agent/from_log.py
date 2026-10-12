"""Recover the last driver.c and spec.json an agent run wrote, from its log.
usage: python3 agent/from_log.py <log-folder> <output-folder>"""
import json, os, re, sys

log = json.load(open(os.path.join(sys.argv[1], 'agent_log.json')))
out = sys.argv[2]
os.makedirs(out, exist_ok=True)
files, edits = {}, []
for s in log:
    cmd = s.get('cmd') or ''
    for name, body in re.findall(r"cat > \S*?(driver\.c|spec\.json) <<'?EOF'?\n(.*?)\nEOF", cmd, re.S):
        files[name] = body
        edits = [e for e in edits if name not in e]      # later sed edits apply after this
    for e in re.findall(r"sed -i [^&;\n]*(?:driver\.c|spec\.json)", cmd):
        edits.append(e)
for name, body in files.items():
    open(os.path.join(out, name), 'w').write(body + '\n')
    print(f'wrote {out}/{name}')
if edits:
    print('\nThe agent also edited these files with sed afterwards — apply by hand:')
    for e in edits:
        print('  ', e)