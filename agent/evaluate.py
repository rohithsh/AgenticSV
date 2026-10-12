import csv, json, os, shutil, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# model name -> environment overrides (API base / key come from .env unless set here)
MODELS = {
    'gpt-oss-120b': {'AGENT_MODEL': 'openai/openai-gpt-oss-120b'},
    'qwen':         {'AGENT_MODEL': 'openai/<your-qwen-model-id>'},
}


def summarize(log):
    """Count what happened in one run."""
    obs = [s['obs'] for s in log]
    cmds = [s['cmd'] or '' for s in log]
    count = lambda text: sum(text in o for o in obs)
    last = cmds[-1] if cmds else ''
    verdict = last.split()[2] if last.startswith('echo TASK_DONE') and len(last.split()) > 2 \
        else 'NO_VERDICT'
    return {
        'verdict': verdict,
        'steps': len(log),
        'iterations': sum(c.startswith('python3 agent/hv.py run') for c in cmds),
        'rules_checked': sum(c.startswith('python3 agent/hv.py check') for c in cmds),
        'refuted': count('"outcome": "REFUTED"'),
        'not_refuted': count('"outcome": "NOT_REFUTED"'),
        'refused_unchecked': count('REFUSED: the rule'),
        'rejected_verdict': count('REJECTED: verdict'),
        'rejected_edit': count('REJECTED: this command changed project files'),
    }


def main(project, target, runs):
    out_dir = os.path.join(ROOT, 'results', f'{project}-{target}-{time.strftime("%Y%m%d-%H%M")}')
    os.makedirs(out_dir)
    rows = []
    for model, env_over in MODELS.items():
        for i in range(runs):
            print(f'=== {model} run {i+1}/{runs} ===', flush=True)
            env = dict(os.environ, **env_over)
            t0 = time.time()
            subprocess.run([sys.executable, 'agent/agent.py', project, target],
                           cwd=ROOT, env=env)
            secs = round(time.time() - t0)
            log_path = os.path.join(ROOT, project, 'verification', target, 'agent_log.json')
            log = json.load(open(log_path)) if os.path.exists(log_path) else []
            shutil.copy(log_path, os.path.join(out_dir, f'{model}-run{i+1}.json')) \
                if os.path.exists(log_path) else None
            row = {'model': model, 'run': i + 1, 'seconds': secs, **summarize(log)}
            rows.append(row)
            print(row, flush=True)

    with open(os.path.join(out_dir, 'results.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader(); w.writerows(rows)
    print(f'\nresults written to {out_dir}/results.csv')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 10)