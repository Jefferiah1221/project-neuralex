"""Reproduce the NEURALEX audit findings from 14 December 2026, offline.

Usage on macOS or Linux with Python 3.12 and a full, trusted Git clone:
    python3.12 -I reproduce.py /path/to/project-neuralex

The four commit IDs below must already be present. Reads pinned Git objects
without checking them out over your work. Runs selected Python modules from
these snapshots against temporary synthetic records. No API calls, credentials,
account data, Docker, market data, network fetches or third-party packages.
Success means the observations reproduced, including the known defects.
"""

import argparse
from collections import Counter
from contextlib import chdir
import csv
import hashlib
import importlib.util
import itertools
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

REFS = {
    'main': 'a54d60813c4dc5229cad694bd3a5d5192f7dead8',
    'pr13': 'a7b902b1c4cd94cf9c46d8c53ed2e01838402f79',
    'pr14': '6e165c16019a90f138616a6a78184e810526f5c2',
    'pr15': 'cc5b9bab54c7977906dc81d33f3961fe8382c1cc',
}
FILES = {
    'main': ('tools/nx_blind_01.py', 'tools/generate_nx_blind_mapping.py',
             'tools/lock_predictions.py', 'scripts/three_agent_review.py'),
    'pr13': ('tools/nx_ai_lab.py',),
    'pr14': ('tools/nx_blind_01.py', 'tools/generate_nx_blind_mapping.py',
             'tools/lock_predictions.py', 'tools/commitment.py',
             'scripts/nx_blind_01_dry_run.py'),
    'pr15': ('tools/lock_predictions.py',),
}


def require(ok, label):
    if not ok:
        raise RuntimeError('Expected audit observation did not reproduce: ' + label)


def stage(repo):
    for version, paths in FILES.items():
        for rel in paths:
            # Read only the reviewed blobs. Never run a checkout or a Git hook.
            obj = REFS[version] + ':' + rel
            result = subprocess.run(
                ['git', '--no-replace-objects', '--no-lazy-fetch', '-C', str(repo),
                 'cat-file', 'blob', obj], capture_output=True, check=False,
            )
            if result.returncode:
                sys.exit('Cannot read ' + obj + '. Use a full trusted clone with all four snapshots and a current Git.')
            target = Path(version, rel)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(result.stdout)


def module(path):
    spec = importlib.util.spec_from_file_location(Path(path).stem, path)
    instance = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(instance)
    return instance


def math_check(blind):
    cycles = set()
    # Trace alternating 8-cycles in K4,4 from A0 in both directions.
    for x in itertools.permutations([1, 2, 3]):
        a = (0,) + x + (0,)
        for b in itertools.permutations(range(4)):
            cycles.add(tuple(sorted(4*a[i+d]+b[i] for i in range(4) for d in (0, 1))))
    require(len(cycles) == 72 and cycles == set(blind.enumerate_valid_splits()), '72 splits')
    counts = (Counter(p) for p in itertools.product(range(8), repeat=4))
    wins = sum(c[0] > max(c[j] for j in range(1, 8)) for c in counts)
    require(wins == 281, 'unique plurality')
    print('Math: 72 splits agree. Fixed correct answer wins 281 of 4,096 uniform patterns.')


def schedule(order):
    output = subprocess.check_output([
        sys.executable, '-I', '-B', 'main/tools/nx_blind_01.py',
        '--split-seed', 'audit-split', '--order-seed', order,
    ])
    return json.loads(output)['test_schedule']


def labels_without_signals():
    truth = schedule('audit-order')
    for seed in ('audit-order', 'different-order'):
        labels = {r['trial_id']: r['meaning'] for r in schedule(seed)}
        matched = sum(labels[r['trial_id']] == r['meaning'] for r in truth)
        if seed == 'audit-order':
            require(matched == 32, 'published seeds')
        print('No signals, order seed', seed, 'matched', matched, 'of 32 labels.')
    return truth


def lock_check(blind, truth):
    generator = module('main/tools/generate_nx_blind_mapping.py')
    mapping = generator.generate_mapping()
    print('Possible one-to-one mappings:', math.factorial(len(mapping)))
    signals = [{'trial_id': r['trial_id'],
                'signal': list(blind.build_signal(mapping, r['meaning'], r['order']))}
               for r in truth]
    manifest = {'run_id': 'audit', 'signals': signals}
    for branch in ('main', 'pr15'):
        lock = module(branch + '/tools/lock_predictions.py')
        kwargs = {'expected_signals': manifest} if branch == 'pr15' else {}
        for case in ('valid', 'wrong IDs', 'reversed signal', 'duplicate header', 'future time'):
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                double = case == 'duplicate header'
                with (root/'test.csv').open('w', newline='', encoding='utf-8') as stream:
                    out = csv.writer(stream)
                    out.writerow(list(lock.REQUIRED_COLUMNS) + (['trial_id'] if double else []))
                    for i, row in enumerate(signals):
                        tid = f'OTHER-{i}' if case == 'wrong IDs' else row['trial_id']
                        pair = row['signal']
                        if i == 0 and case == 'reversed signal':
                            pair = pair[::-1]
                        stamp = '2099-01-01T00:00:00Z' if case == 'future time' else '2026-12-11T00:00:00Z'
                        out.writerow(['audit', tid, *pair, 'A1', 'B1', '3', stamp] + ([tid] if double else []))
                try:
                    rec, locked, _ = lock.create_prediction_lock(
                        root/'test.csv', root/'record.json', root/'receipt.json', 'audit', **kwargs)
                    require(hashlib.sha256(locked.read_bytes()).hexdigest() == rec['predictions_sha256'], 'digest')
                    accepted = True
                except ValueError:
                    accepted = False
                require(accepted == (branch == 'main' or case in ('valid', 'future time')), branch+' '+case)
                print(branch, case, 'accepted' if accepted else 'rejected')

def metadata_control():
    lab = module('pr13/tools/nx_ai_lab.py')
    for seed in (1, 2, 3):
        _, packet, truth = lab._make_sender(seed)
        count = 0
        for row in packet['held_out_signals']:
            trial = row['trial_id']
            a, b = lab.HELD_OUT_EDGES[int(trial.split('-')[1])-1]
            count += truth['held_out_labels'][trial] == {'A': a, 'B': b}
        require(count == 16, 'ID-only score')
        print('PR 13, seed', seed, 'matched', count, 'of 16 from ID only.')


def rehearsal_control():
    dry = module('pr14/scripts/nx_blind_01_dry_run.py')
    actual_lock = dry.lock_predictions.create_prediction_lock

    def change_synthetic_answers(*args):
        receipt, path, receipt_file = actual_lock(*args)
        document = json.loads(path.read_bytes())
        for row in document['predictions']:
            row['predicted_A_value'] = 'A1' if row['predicted_A_value'] != 'A1' else 'A2'
        path.write_text(json.dumps(document), encoding='utf-8')
        require(hashlib.sha256(path.read_bytes()).hexdigest() != receipt['predictions_sha256'],
                'synthetic record differs from receipt')
        return receipt, path, receipt_file

    normal = dry.run_dry_run()
    with patch.object(dry.lock_predictions, 'create_prediction_lock', change_synthetic_answers):
        changed = dry.run_dry_run()
    for item in (normal, changed):
        require(item['status'] == 'PASS' and item['synthetic_oracle_plurality_score'] == '8/8',
                'PR 14 rehearsal outcome')
    print('PR 14 returned PASS 8/8 before and after changing all 32 locked A answers.')


def review_control():
    review = module('main/scripts/three_agent_review.py')
    skeleton = '\n'.join(['Verdict:', 'Critical / major / minor issues:',
                          'Calculations and derivations:', 'Tests actually performed:',
                          'Edits recommended:', 'Remaining uncertainty:', '.' * 700])
    require(review.validate_review_text(skeleton) == skeleton, 'empty review')
    print('Main accepted review headings padded with punctuation.')
    with patch.object(review.urllib.request, 'urlopen', side_effect=TimeoutError('synthetic')) as service:
        try:
            review.http_json('https://example.invalid/', {}, retries=3)
        except TimeoutError:
            require(service.call_count == 1, 'read timeout')
            print('Synthetic read timeout escaped after one mocked attempt.')
        else:
            raise RuntimeError('Expected a timeout from mock.')


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('clone', type=Path)
    args = parser.parse_args()
    clone = args.clone.resolve(strict=True)
    sys.dont_write_bytecode = True
    with tempfile.TemporaryDirectory() as temp, chdir(temp):
        stage(clone)
        # Deliberately remove provider variables before importing any reviewed module.
        with patch.dict(os.environ, {'PATH': os.environ.get('PATH', '')}, clear=True):
            blind = module('main/tools/nx_blind_01.py')
            math_check(blind)
            lock_check(blind, labels_without_signals())
            metadata_control()
            rehearsal_control()
            review_control()
    print('All expected observations reproduced. This is not a trading test.')


if __name__ == '__main__':
    run()
