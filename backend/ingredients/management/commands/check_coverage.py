from django.core.management.base import BaseCommand, CommandError

from ingredients.services.coverage import coverage_report, prune_to_common
from ingredients.services.targets import MIN_ROWS_PER_MARKET


class Command(BaseCommand):
    help = '서울 소매 5곳의 공통 품종 시세 건수를 확인하고, 필요하면 공통이 아닌 시세를 삭제합니다.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--prune',
            action='store_true',
            help='5곳 모두에 없는 소매 시세를 삭제합니다.',
        )
        parser.add_argument(
            '--min-rows',
            type=int,
            default=MIN_ROWS_PER_MARKET,
        )

    def handle(self, *args, **options):
        if options['prune']:
            deleted = prune_to_common()
            self.stdout.write(f'공통이 아닌 소매 시세 {deleted}건을 삭제했습니다.')

        report = coverage_report()

        self.stdout.write('\n[서울 소매 5곳 공통 시세]')
        for name, count in sorted(report['rows_by_market'].items()):
            self.stdout.write(f'{name}: {count}건')

        self.stdout.write(f"공통 품종: {report['common_variants']}개")
        self.stdout.write(f"공통 (품종, 조사일) 조합: {report['common_pairs']}개")

        if report['dates']:
            self.stdout.write(
                f"조사일: {report['dates'][0]} ~ {report['dates'][-1]} "
                f"({len(report['dates'])}일)"
            )

        short = [
            name
            for name, count in report['rows_by_market'].items()
            if count < options['min_rows']
        ]

        if not report['rows_by_market'] or short:
            raise CommandError(
                f"시장별 {options['min_rows']}건 미만입니다. "
                '조사일 범위를 넓히거나 품목을 늘려 다시 수집하세요.'
            )

        self.stdout.write(self.style.SUCCESS('시장별 목표 건수를 충족했습니다.'))
