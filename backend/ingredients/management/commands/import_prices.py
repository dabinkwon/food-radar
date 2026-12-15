from datetime import datetime, timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from ingredients.models import (
    Ingredient,
    Variant,
    Market,
    MarketPrice,
    PriceTrend,
)

from ingredients.services.collector import (
    collect_daily_prices,
    collect_price_fluctuations,
)

from ingredients.services.importer import (
    import_market_prices,
    import_price_trends,
)

from ingredients.services.targets import PRESETS


# 기본 수집 대상 식자재
# 서울 소매 5곳이 모두 파는 품종이 있는 식자재 (check_coverage 기준)
DEFAULT_ITEMS = [
    '쌀',
    '찹쌀',
    '혼식곡',
    '현미',
    '보리쌀',
    '콩',
    '팥',
    '녹두',
    '고구마',
    '감자',
    '시금치',
    '상추',
    '갓',
    '토마토',
    '딸기',
    '당근',
    '풋고추',
    '붉은고추',
    '양파',
    '파',
    '생강',
    '고춧가루',
    '미나리',
    '깻잎',
    '부추',
    '피망',
    '깐마늘(국산)',
    '방울토마토',
    '땅콩',
    '느타리버섯',
    '팽이버섯',
    '새송이버섯',
    '마른멸치',
    '마른미역',
    '굴',
    '가리비',
    '건다시마',
]


class Command(BaseCommand):
    help = '농산물 가격 데이터를 일괄 수집하고 DB에 저장합니다.'

    def add_arguments(self, parser):
        parser.add_argument('--start-date', required=True)
        parser.add_argument('--end-date', required=True)

        parser.add_argument(
            '--items',
            nargs='+',
            default=DEFAULT_ITEMS,
        )

        parser.add_argument(
            '--all-items',
            action='store_true',
        )

        parser.add_argument(
            '--channel-code',
            choices=['01'],
            default=None,
        )

        parser.add_argument(
            '--num-rows',
            type=int,
            default=1000,
        )

        parser.add_argument(
            '--skip-trends',
            action='store_true',
        )

        # 서비스 비교 대상(시장·단위)만 저장
        parser.add_argument(
            '--preset',
            choices=sorted(PRESETS),
            default=None,
        )

    def handle(self, *args, **options):
        # 실행 옵션
        start_date = options['start_date']
        end_date = options['end_date']
        channel_code = options['channel_code']
        num_rows = options['num_rows']

        preset = PRESETS.get(options['preset'], {})
        market_codes = preset.get('market_codes')
        units = preset.get('units')

        if channel_code is None:
            channel_code = preset.get('channel_code')

        # 날짜 검증
        try:
            if (
                len(start_date) != 8
                or len(end_date) != 8
            ):
                raise ValueError

            start = datetime.strptime(
                start_date, '%Y%m%d'
            ).date()

            end = datetime.strptime(
                end_date, '%Y%m%d'
            ).date()

        except ValueError:
            raise CommandError(
                '날짜는 YYYYMMDD 형식으로 입력해주세요.'
            )

        if start > end:
            raise CommandError(
                '시작일은 종료일보다 늦을 수 없습니다.'
            )

        if not 1 <= num_rows <= 1000:
            raise CommandError(
                '페이지당 요청 건수는 1~1000이어야 합니다.'
            )

        # 전체 수집 통계
        daily_stats = {
            'total': 0,
            'created': 0,
            'updated': 0,
            'skipped': 0,
        }

        trend_stats = daily_stats.copy()

        self.stdout.write(
            self.style.SUCCESS('공공데이터 수집 시작')
        )

        self.stdout.write(
            f'수집 기간: {start} ~ {end}'
        )

        try:
            # 가격 등락 데이터 수집 및 저장
            if not options['skip_trends']:
                current = start

                while current <= end:
                    survey_date = current.strftime('%Y%m%d')

                    self.stdout.write(
                        f'\n[가격 등락 수집] {survey_date}'
                    )

                    rows = collect_price_fluctuations(
                        survey_date=survey_date,
                        num_rows=num_rows,
                        channel_code=channel_code,
                    )

                    stats = import_price_trends(rows, units=units)
                    self.merge_stats(trend_stats, stats)

                    current += timedelta(days=1)

            # DB에 저장된 품목코드 활용
            if options['all_items']:
                ingredients = Ingredient.objects.all()

            else:
                ingredients = Ingredient.objects.filter(
                    name__in=options['items']
                )

                found_names = set(
                    ingredients.values_list('name', flat=True)
                )

                missing_names = (
                    set(options['items']) - found_names
                )

                if missing_names:
                    self.stdout.write(
                        self.style.WARNING(
                            '미등록 품목: '
                            + ', '.join(sorted(missing_names))
                        )
                    )

            ingredients = list(
                ingredients.order_by(
                    'category_code',
                    'item_code',
                )
            )

            if not ingredients:
                raise CommandError(
                    '수집할 식자재 품목이 없습니다.'
                )

            total_items = len(ingredients)

            # 품목별 시장 가격 수집 및 저장
            for index, ingredient in enumerate(
                ingredients, start=1
            ):
                self.stdout.write(
                    f'\n[{index}/{total_items}] '
                    f'{ingredient.name} 가격 수집'
                )

                rows = collect_daily_prices(
                    start_date=start_date,
                    end_date=end_date,
                    category_code=ingredient.category_code,
                    item_code=ingredient.item_code,
                    num_rows=num_rows,
                    channel_code=channel_code,
                )

                with transaction.atomic():
                    stats = import_market_prices(
                        rows,
                        market_codes=market_codes,
                        units=units,
                    )

                self.merge_stats(daily_stats, stats)

                self.stdout.write(
                    f"신규: {stats['created']}건 / "
                    f"갱신: {stats['updated']}건 / "
                    f"제외: {stats['skipped']}건"
                )

        except CommandError:
            raise

        except Exception as e:
            raise CommandError(
                f'데이터 수집 또는 적재 실패: {e}'
            ) from None

        # 최종 수집 결과
        self.print_stats('시장 가격', daily_stats)
        self.print_stats('가격 등락', trend_stats)

        self.stdout.write('\n[전체 DB 저장 현황]')

        self.stdout.write(
            f'식자재: {Ingredient.objects.count()}건'
        )
        self.stdout.write(
            f'품종 및 등급: {Variant.objects.count()}건'
        )
        self.stdout.write(
            f'시장: {Market.objects.count()}건'
        )
        self.stdout.write(
            f'시장 가격: {MarketPrice.objects.count()}건'
        )
        self.stdout.write(
            f'가격 등락: {PriceTrend.objects.count()}건'
        )

        self.stdout.write(
            self.style.SUCCESS('\n공공데이터 적재 완료')
        )

    # 수집 통계 합산
    def merge_stats(self, total_stats, stats):
        for key in total_stats:
            total_stats[key] += stats[key]

    # 수집 결과 출력
    def print_stats(self, title, stats):
        self.stdout.write(f'\n[{title} 적재 결과]')
        self.stdout.write(f"전체: {stats['total']}건")
        self.stdout.write(f"신규: {stats['created']}건")
        self.stdout.write(f"갱신: {stats['updated']}건")
        self.stdout.write(f"제외: {stats['skipped']}건")