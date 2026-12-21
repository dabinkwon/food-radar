"""합성 영수증으로 인식 정확도를 재서 프롬프트를 비교한다. GMS를 실제로 호출한다(키 필요).

예) python manage.py evaluate_receipts --set dev --repeat 3 --prompts original,current
"""
import json
import os
import tempfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand
from rest_framework.exceptions import APIException

from datetime import date

from purchases import receipt
from purchases.receipt_prompts import CANDIDATES, ORIGINAL
from purchases.receipt_samples import generate

# 개발용(프롬프트를 고치며 보는 것)과 검증용(고친 뒤 한 번만 보는 것)은 seed가 달라 서로 다른 영수증이다.
SETS = {'dev': 1, 'holdout': 2}
# 평가는 날짜가 고정돼야 다시 돌려도 같은 조건이다. 샘플 날짜는 모두 이 날짜 이전이다.
EVAL_TODAY = date(2026, 12, 21)


def prompt_table():
    table = {'original': ORIGINAL, 'current': receipt.PROMPT}
    table.update(CANDIDATES)
    return table


def run_once(sample, prompt):
    with open(sample.path, 'rb') as f:
        upload = SimpleUploadedFile(os.path.basename(sample.path), f.read(), content_type='image/jpeg')
    try:
        return {'ok': receipt.analyze_receipt(upload, prompt, EVAL_TODAY)}
    except APIException as error:
        # 422는 "못 읽음"으로 답을 보류한 것이고, 그 밖의 오류(502 등)는 평가에서 뺀다.
        return {'abstain': True} if error.status_code == 422 else {'error': error.status_code}


def judge(sample, outcome):
    """한 번의 결과를 항목별로 correct / wrong / abstain 으로 가른다."""
    if 'error' in outcome:
        return None
    truth_amounts = sorted(amount for _, amount in sample.items)
    if outcome.get('abstain'):
        return {'total': 'abstain', 'date': 'abstain', 'items': 'abstain', 'store': 'abstain', 'recall': 0.0}
    result = outcome['ok']
    got = sorted(i['amount_krw'] for i in result['items'])
    remaining = list(truth_amounts)
    matched = 0
    for amount in got:
        if amount in remaining:
            remaining.remove(amount)
            matched += 1
    return {
        'total': 'correct' if result['total_krw'] == sample.total else 'wrong',
        'date': 'abstain' if result['purchased_at'] is None else ('correct' if result['purchased_at'] == sample.date else 'wrong'),
        'items': 'correct' if got == truth_amounts else 'wrong',
        'store': 'abstain' if not result['store_name'] else ('correct' if result['store_name'].strip() == sample.store else 'wrong'),
        'recall': matched / len(truth_amounts),
    }


def pct(part, whole):
    return f'{100 * part / whole:5.1f}%' if whole else '   - '


class Command(BaseCommand):
    help = '합성 영수증으로 영수증 인식 정확도를 재고 프롬프트를 비교한다.'

    def add_arguments(self, parser):
        parser.add_argument('--set', choices=sorted(SETS), default='dev')
        parser.add_argument('--count', type=int, default=14)
        parser.add_argument('--repeat', type=int, default=3)
        parser.add_argument('--prompts', default='original,current')
        parser.add_argument('--workers', type=int, default=4)
        parser.add_argument('--dir', default='', help='샘플 이미지를 저장할 폴더(기본: 임시 폴더)')
        parser.add_argument('--json', default='', help='실행별 결과를 저장할 JSON 경로')

    def handle(self, *args, **options):
        table = prompt_table()
        names = [n.strip() for n in options['prompts'].split(',') if n.strip()]
        unknown = [n for n in names if n not in table]
        if unknown:
            self.stderr.write(f'알 수 없는 프롬프트: {unknown} (사용 가능: {sorted(table)})')
            return

        directory = options['dir'] or tempfile.mkdtemp(prefix='receipt_eval_')
        samples = generate(directory, options['count'], SETS[options['set']], prefix=options['set'][0])
        self.stdout.write(f'샘플 {len(samples)}장 ({options["set"]}), 프롬프트 {names}, 각 {options["repeat"]}회 → {directory}\n')

        jobs = [(n, s, r) for n in names for s in samples for r in range(options['repeat'])]
        with ThreadPoolExecutor(max_workers=options['workers']) as pool:
            outcomes = list(pool.map(lambda job: run_once(job[1], table[job[0]]), jobs))

        rows = defaultdict(list)       # 프롬프트 → 판정 목록
        errors = defaultdict(int)
        records = []
        for (name, sample, run), outcome in zip(jobs, outcomes):
            verdict = judge(sample, outcome)
            if verdict is None:
                errors[name] += 1
            else:
                rows[name].append((sample, verdict))
            records.append({
                'prompt': name, 'sample': sample.name, 'layout': sample.layout, 'degradation': sample.degradation,
                'run': run, 'outcome': outcome, 'verdict': verdict,
            })

        self.report(names, rows, errors)
        if options['json']:
            with open(options['json'], 'w', encoding='utf-8') as f:
                json.dump(records, f, ensure_ascii=False, indent=1)

    def report(self, names, rows, errors):
        w = self.stdout.write
        w('프롬프트별 정확도 (정답/오답/보류 비율, 보류=null이거나 읽기 실패해 사용자 입력으로 넘김)')
        w(f'{"프롬프트":<12}{"횟수":>5} | {"총액 정답":>9}{"오답":>8}{"보류":>8} | {"구매일 정답":>10}{"오답":>8}{"보류":>8} | {"품목금액 완전일치":>12}{"재현율":>8} | {"가게명":>7} | {"안전":>6}')
        for name in names:
            data = rows[name]
            n = len(data)
            if not n:
                w(f'{name:<12} 결과 없음 (오류 {errors[name]}건)')
                continue
            count = lambda key, val: sum(1 for _, v in data if v[key] == val)
            # 안전: 총액과 구매일이 둘 다 "틀리지 않음"(정답 또는 보류)인 비율
            safe = sum(1 for _, v in data if v['total'] != 'wrong' and v['date'] != 'wrong')
            recall = sum(v['recall'] for _, v in data) / n
            w(
                f'{name:<12}{n:>5} | {pct(count("total", "correct"), n):>9}{pct(count("total", "wrong"), n):>8}{pct(count("total", "abstain"), n):>8}'
                f' | {pct(count("date", "correct"), n):>10}{pct(count("date", "wrong"), n):>8}{pct(count("date", "abstain"), n):>8}'
                f' | {pct(count("items", "correct"), n):>12}{recall * 100:7.1f}% | {pct(count("store", "correct"), n):>7} | {pct(safe, n):>6}'
                + (f'   (오류 {errors[name]}건 제외)' if errors[name] else '')
            )
        w('\n촬영 상태별 총액 정답률 / 총액 오답률')
        kinds = sorted({s.degradation for data in rows.values() for s, _ in data})
        w(f'{"상태":<12}' + ''.join(f'{n:>22}' for n in names))
        for kind in kinds:
            cells = []
            for name in names:
                sub = [v for s, v in rows[name] if s.degradation == kind]
                cells.append(f'{pct(sum(1 for v in sub if v["total"] == "correct"), len(sub))} / {pct(sum(1 for v in sub if v["total"] == "wrong"), len(sub))}')
            w(f'{kind:<12}' + ''.join(f'{c:>22}' for c in cells))
        w('\n오답이 난 사례(총액 또는 구매일)')
        for name in names:
            seen = set()
            for sample, v in rows[name]:
                if (v['total'] == 'wrong' or v['date'] == 'wrong') and (name, sample.name) not in seen:
                    seen.add((name, sample.name))
                    w(f'  [{name}] {sample.name} ({sample.layout}/{sample.degradation}) 총액 {v["total"]}, 구매일 {v["date"]}')
