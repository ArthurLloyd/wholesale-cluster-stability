"""Recheck the archived experiment locally using the current Python environment."""
from pathlib import Path
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
RUN = '复跑_20261228_204046'


def main():
    if not __debug__:
        raise SystemExit("Checks require normal Python mode without -O.")
    jobs = [
        ['verify_r8.py', RUN, '--control', RUN + '/等次数对照_20261228_204641', '--full'],
        ['spend_profile.py', RUN, '--check', RUN + '/品类核对_20261228_205555'],
        ['check_spending.py', RUN],
        ['feature_check.py', RUN, '--check', RUN + '/特征补充_20261228_223233_834822'],
        ['robustness.py', RUN, '补充统计', '--check'],
    ]
    env = dict(os.environ, MPLBACKEND='Agg', PYTHONDONTWRITEBYTECODE='1')
    for args in jobs:
        print(f'Checking {args[0]}', flush=True)
        subprocess.run([sys.executable, '-X', 'utf8', *args], cwd=ROOT, env=env, check=True)
    print('R8 ALL CHECKS PASS')


if __name__ == '__main__':
    main()
