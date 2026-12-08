import glob
import json, os, re, sys, time
import subprocess

import litellm

from llm import MODEL
from litellm import completion
from container import run

litellm.suppress_debug_info = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API_BASE = os.environ.get('AGENT_API_BASE')
REASONING = os.environ.get('AGENT_REASONING', 'low')


SYSTEM = r"""You are a verification agent in a Linux shell. The repository is
in /work; use paths relative to /work in commands.

Goal: verify a C function with CBMC, and find out whether a reported
violation is a real bug or a false alarm caused by a mock.

Each reply: one short thought, then ONE ```bash block with ONE command, then
STOP. Never write the command's output yourself; you will receive it.
Do not read files in agent/ — use `python3 agent/hv.py help` instead.

Start with: python3 agent/hv.py help
Then follow the NEXT line printed by each tool.

You write a small C driver that calls the target the way a real caller would;
`schema` explains the format.

Every assertion in the code is part of what is checked. 
If one fails on the real program, that is a real bug.

Never edit the project's source files. Only write files under
<project>/verification/.

Check the build flags before running CBMC.

When finished run: echo TASK_DONE <verdict> <one-line summary>
"""

def compact(messages, keep=5, limit=1000):
    """Shorten old tool outputs; keep the system prompt, the task and the latest outputs intact."""
    outputs = [i for i, m in enumerate(messages) if m['role'] == 'user'][1:]   # skip the task
    for i in outputs[:-keep]:
        c = messages[i]['content']
        if len(c) > limit:
            messages[i]['content'] = c[:limit] + f'\n... [{len(c) - limit} chars omitted; rerun the command if needed]'

def chat(messages, attempts=3, temperature=0.0):
    kw = {'api_base': API_BASE} if API_BASE else {}
    #if REASONING == 'off':
    #    kw['extra_body'] = {'chat_template_kwargs': {'enable_thinking': False}}
    #else:
    kw['reasoning_effort'] = REASONING
    for i in range(attempts):
        try:
            r = completion(model=MODEL, messages=messages,
                           timeout=180, num_retries=2, max_completion_tokens=8192,
                           drop_params=True, **kw)
            text = r.choices[0].message.content
            if text:
                return text
            print(f'  (empty reply, finish_reason={r.choices[0].finish_reason}; '
                  f'retry {i + 1})', flush=True)
        except Exception as e:
            print(f'  (model error: {type(e).__name__}: {str(e)[:300]}; retry {i + 1})',
                  flush=True)
            time.sleep(60)
    raise RuntimeError('model unavailable after retries')

def tool_verdicts(project):
    vdir = os.path.join(ROOT, project, 'verification')
    found = {'GAVE_UP'}

    def outcome(path):
        try:
            return json.load(open(path)).get('outcome')
        except Exception:
            return None

    # a confirmed failure on the real program is a fact, whenever it happened
    for name in ('replay.json', 'test_manual.json'):
        for p in glob.glob(os.path.join(vdir, '**', name), recursive=True):
            if outcome(p) == 'REPRODUCED':
                found.add('REPRODUCED')

    # "clean" or "guarded" only from the most recent run
    runs = glob.glob(os.path.join(vdir, '**', 'verify.json'), recursive=True)
    if runs:
        latest = max(runs, key=os.path.getmtime)
        if outcome(latest) == 'NO_VIOLATION_FOUND' and 'REPRODUCED' not in found:
            found.add('NO_VIOLATION_FOUND')
        rp = os.path.join(os.path.dirname(latest), 'replay.json')
        if os.path.exists(rp) and outcome(rp) == 'GUARDED':
            found.add('GUARDED')
    return found

def snapshot(project):
    """Hash every project file outside verification/."""
    rc, out, _ = run(f"cd {project} && find . -path ./verification -prune -o -type f "
                     f"-print0 | sort -z | xargs -0 sha256sum")
    return out

def save_pristine(project):
    """Keep an untouched copy of the project (inside the container, outside /work)."""
    run(f'rm -rf /tmp/pristine && mkdir -p /tmp/pristine && '
        f'cd {project} && tar --exclude=./verification -cf - . | tar -xf - -C /tmp/pristine')


def restore_pristine(project):
    run(f'cd /tmp/pristine && tar -cf - . | tar -xf - -C /work/{project}')

def extract_command(text):
    if not text:
        return None, ''
    m = re.search(r'```bash\s*\n(.*?)```', text, re.DOTALL)
    if not m:
        return None, text
    return m.group(1).strip(), text[:m.end()]


def agent(task, project, max_steps=100, log_path=None):
    messages = [{'role': 'system', 'content': SYSTEM},
                {'role': 'user', 'content': task}]
    log, seen, refusals = [], {}, 0
    temp = 0.0

    save_pristine(project)
    base = snapshot(project)

    def save_log():
        if log_path:
            os.makedirs(os.path.dirname(log_path), exist_ok=True)
            open(log_path, 'w').write(json.dumps(log, indent=2))

    for step in range(max_steps):
        compact(messages)
        size = sum(len(m['content']) for m in messages)
        print(f'[{step}] waiting for model... (history: {size} chars)', flush=True)
        t0 = time.time()
        try:
            reply = chat(messages, temperature=temp)
        except RuntimeError as e:
            log.append({'step': step, 'cmd': None, 'obs': f'ABORTED: {e}'})
            save_log()
            print(f'[{step}] ABORTED: {e}')
            break
        print(f'[{step}] model replied after {time.time() - t0:.0f}s', flush=True)

        cmd, kept = extract_command(reply)
        messages.append({'role': 'assistant', 'content': kept})   # drop invented output

        # --- no command in the reply ---
        if cmd is None:
            print(f'[{step}] (no command) reply was:\n{reply[:500]}\n')
            obs = 'Error: your reply must contain one ```bash block. Try again.'

        # --- finishing: handled here, never sent to the shell ---
        elif re.search(r'TASK_DONE', cmd):
            m = re.search(r'TASK_DONE\s+["\']?(\w+)', cmd)
            verdict = m.group(1) if m else ''
            produced = tool_verdicts(project)
            if verdict in produced:
                log.append({'step': step, 'cmd': cmd, 'obs': 'accepted'})
                save_log()
                print(f'[{step}] DONE: {cmd}')
                break
            obs = (f'REJECTED: verdict "{verdict}" was not reported by any tool. '
                   f'Allowed now: {sorted(produced)}. If you believe there is a real '
                   'bug, confirm it with `hv test` on the real program.')

        # --- normal command ---
        else:
            seen[cmd] = seen.get(cmd, 0) + 1
            if seen[cmd] > 5:
                # rule: stop runaway repetition
                refusals += 1
                obs = (f'REFUSED: you have run this exact command {seen[cmd] - 1} times with the '
                       'same result. It was not executed. Change your approach: re-read the last '
                       'NEXT hint, the spec, or the driver.')
                if refusals >= 10:
                    log.append({'step': step, 'cmd': cmd, 'obs': 'GAVE_UP: stuck repeating'})
                    save_log()
                    print(f'[{step}] GAVE_UP: stuck repeating')
                    break
            else:
                refusals = 0
                rc, out, err = run(cmd, timeout=300)
                obs = f'exit code: {rc}\n{out}{err}'[-3000:]

                # rule: project files are read-only
                if snapshot(project) != base:
                    restore_pristine(project)
                    obs += ('\nREJECTED: this command changed project files outside '
                            'verification/. The change was undone. Only write files under '
                            f'{project}/verification/.')

                if seen[cmd] >= 3:
                    obs += (f'\nNOTE: you have run this exact command {seen[cmd]} times. '
                            'Repeating it will not change the result. Try something different.')

        temp = 0.7 if obs.startswith('REFUSED') else 0.0
        ran = any(e['cmd'] and 'agent/hv.py run' in e['cmd'] for e in log)
        if step >= 20 and not ran:
            obs += ('\nNOTE: you have explored for 20 steps without running the tools. '
                    'You know enough to start: write driver.c and spec.json now, then `run`. '
                    'You can refine them afterwards.')
        print(f'[{step}] $ {cmd}\n{obs[:300]}\n')
        log.append({'step': step, 'cmd': cmd, 'obs': obs})
        save_log()                                  # saved after every step
        messages.append({'role': 'user', 'content': obs})

    return log

def save_run(project, target, stamp, log_path, max_steps):
    """Copy everything from this run to results/, whatever the outcome."""
    dest = os.path.join(ROOT, 'results', f'{project}-{target}-{stamp}')
    os.makedirs(dest, exist_ok=True)
    vdir = os.path.join(ROOT, project, 'verification')
    if os.path.exists(vdir):
        subprocess.run(['sudo', 'cp', '-r', vdir, dest])
    if os.path.exists(log_path):
        shutil.copy(log_path, dest)

    # what produced this result
    final = ''
    try:
        last = json.load(open(log_path))[-1]
        final = last.get('cmd') or last.get('obs') or ''
    except Exception:
        pass
    commit = subprocess.run(['git', '-C', ROOT, 'rev-parse', 'HEAD'],
                            capture_output=True, text=True).stdout.strip()
    _, cbmc_ver, _ = run('cbmc --version')
    meta = {'project': project, 'target': target, 'started': stamp,
            'model': MODEL, 'reasoning': os.environ.get('AGENT_REASONING', 'low'),
            'max_steps': max_steps, 'agent_commit': commit,
            'cbmc': cbmc_ver.strip(), 'final_step': final[:300]}
    open(os.path.join(dest, 'meta.json'), 'w').write(json.dumps(meta, indent=2))
    subprocess.run(['sudo', 'chown', '-R', f'{os.getuid()}:{os.getgid()}', dest])
    print(f'saved: {dest}')


if __name__ == '__main__':
    import shutil, time
    project, target = sys.argv[1], sys.argv[2]
    stamp = time.strftime('%Y%m%d-%H%M%S')

    # clean start: move earlier results out of the project
    vdir = os.path.join(ROOT, project, 'verification')
    if os.path.exists(vdir):
        archive = os.path.join(ROOT, 'runs', f'{project}-{stamp}-previous')
        os.makedirs(os.path.dirname(archive), exist_ok=True)
        subprocess.run(['sudo', 'mv', vdir, archive])

    # log lives outside the project
    log_dir = os.path.join(ROOT, 'logs', f'{project}-{target}-{stamp}')
    os.makedirs(log_dir, exist_ok=True)

    task = (f'Project directory: {project}\nTarget function: {target}\n'
            f'Verify the target and report the final verdict.')
    max_steps = 60
    log_path = os.path.join(log_dir, 'agent_log.json')
    try:
        agent(task, project, max_steps=max_steps, log_path=log_path)
    finally:
        save_run(project, target, stamp, log_path, max_steps)
    print(f'log: {log_dir}/agent_log.json')