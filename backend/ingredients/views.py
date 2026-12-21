from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.db.models import Avg, OuterRef, Prefetch, Q, Subquery
from rest_framework.generics import ListAPIView, RetrieveAPIView, get_object_or_404
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Ingredient, Market, MarketPrice, PriceTrend, Variant
from .services.comparable import comparable_variant_ids
from .services.price_comparison import comparison_stats
from .serializers import (
    IngredientDetailSerializer,
    IngredientSerializer,
    MarketPriceHistorySerializer,
    MarketPriceQuerySerializer,
    MarketPriceSerializer,
    MarketSerializer,
    PriceDateQuerySerializer,
    PriceHistoryQuerySerializer,
    PriceSummarySerializer,
    PriceTrendSerializer,
)


# 가장 최근 조사일의 시세를 기준으로 삼는다.
LATEST_OBSERVATION_ORDER = ('-survey_date', 'pk')


# 직전 영업일을 찾을 때 거슬러 올라갈 최대 일수 (주말·연휴를 건너뛰기 위함)
PREVIOUS_OBSERVATION_DAYS = 4


# 등락률을 계산할 때 비교할 과거 조사일의 간격 범위 (일)
TREND_GAP_DAYS = {
    'change_1d_pct': (1, PREVIOUS_OBSERVATION_DAYS),
    'change_1w_pct': (7, 10),
    'change_1m_pct': (30, 33),
}


def comparable_observations(observations, reference):
    return observations.filter(
        channel=reference.channel, unit=reference.unit, unit_size=reference.unit_size,
    )


def average_price_by_date(observations):
    rows = observations.filter(price_per_kg__gt=0).values('survey_date').annotate(
        average=Avg('price_per_kg')
    )
    return {row['survey_date']: row['average'] for row in rows}


# 다른 금액 필드와 같게 소수 둘째 자리 문자열로 내보낸다.
def format_decimal(value):
    return format(value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP), 'f')


def change_percent(current, previous):
    return ((current - previous) * 100 / previous).quantize(
        Decimal('0.01'), rounding=ROUND_HALF_UP
    )


# 시장 시세의 날짜별 평균으로 평균가와 등락률을 계산한다.
# 비교할 과거 조사일이 없으면 해당 등락률은 None으로 둔다.
def trend_from_prices(observations, survey_date):
    averages = average_price_by_date(observations)
    current = averages.get(survey_date)
    if current is None:
        return None

    result = {
        'survey_date': survey_date.isoformat(),
        'avg_price_per_kg': format_decimal(current),
    }
    for field, (min_gap, max_gap) in TREND_GAP_DAYS.items():
        gaps = [
            (survey_date - other).days for other in averages
            if min_gap <= (survey_date - other).days <= max_gap
        ]
        previous = averages[survey_date - timedelta(days=min(gaps))] if gaps else None
        result[field] = format_decimal(change_percent(current, previous)) if previous else None
    result['change_1y_pct'] = None
    return result


class MarketListView(ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = MarketSerializer
    pagination_class = None

    def get_queryset(self):
        markets = Market.objects.order_by('region_code', 'name', 'pk')
        region = self.request.query_params.get('region', '').strip()
        if region:
            markets = markets.filter(Q(region_code=region) | Q(region_name=region))
        return markets


# ?comparable=true 이면 시장 추천에서 비교할 수 있는 품목·품종만 돌려준다.
def wants_comparable(request):
    return request.query_params.get('comparable', '').strip().lower() in ('1', 'true')


class IngredientListView(ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = IngredientSerializer
    pagination_class = None

    def get_queryset(self):
        ingredients = Ingredient.objects.order_by('name', 'pk')
        query = self.request.query_params.get('q', '').strip()
        if query:
            ingredients = ingredients.filter(name__icontains=query)
        if wants_comparable(self.request):
            ingredients = ingredients.filter(variants__in=comparable_variant_ids()).distinct()
        return ingredients


class IngredientDetailView(RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = IngredientDetailSerializer

    def get_queryset(self):
        variants = Variant.objects.order_by('variety_name', 'grade_name', 'pk')
        if wants_comparable(self.request):
            variants = variants.filter(pk__in=comparable_variant_ids())
        return Ingredient.objects.prefetch_related(Prefetch('variants', queryset=variants))


class IngredientPricesView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        query = MarketPriceQuerySerializer(data=request.query_params.dict())
        query.is_valid(raise_exception=True)
        params = query.validated_data
        variant = get_object_or_404(Variant, pk=params['variant_id'], ingredient_id=pk)

        market_prices = MarketPrice.objects.filter(variant=variant)
        if 'market_id' in params:
            market_prices = market_prices.filter(market_id=params['market_id'])
        if 'region' in params:
            region = params['region']
            market_prices = market_prices.filter(
                Q(market__region_code=region) | Q(market__region_name=region)
            )
        if 'channel' in params:
            market_prices = market_prices.filter(channel=params['channel'])

        prices = market_prices
        if 'date' in params:
            prices = prices.filter(survey_date=params['date'])
        reference = prices.order_by(*LATEST_OBSERVATION_ORDER).first()
        if reference is None:
            return Response({'survey_date': None, 'channel': params.get('channel'), 'prices': []})

        comparable = comparable_observations(market_prices, reference)
        prices = (
            comparable.filter(survey_date=reference.survey_date)
            .select_related('market').order_by('market_id')
        )

        # 같은 시장의 직전 영업일(가장 최근 이전 조사일) 값과 비교한다.
        # 주말·공휴일은 조사가 없으므로 달력상 전날이 아니라 직전 관측값을 쓰고,
        # 너무 오래된 값은 전일 대비로 보기 어려워 제외한다.
        previous_prices = {}
        window_start = reference.survey_date - timedelta(days=PREVIOUS_OBSERVATION_DAYS)
        for market_id, previous_price in comparable.filter(
            survey_date__lt=reference.survey_date, survey_date__gte=window_start,
            price_per_kg__gt=0,
        ).order_by('market_id', '-survey_date').values_list('market_id', 'price_per_kg'):
            previous_prices.setdefault(market_id, previous_price)

        for price in prices:
            previous = previous_prices.get(price.market_id)
            price.prev_price_per_kg = previous
            price.change_1d_pct = None
            if previous is not None and price.price_per_kg is not None:
                price.change_1d_pct = (price.price_per_kg - previous) * 100 / previous

        return Response({
            'survey_date': reference.survey_date.isoformat(),
            'channel': reference.channel,
            'prices': MarketPriceSerializer(prices, many=True).data,
        })


class IngredientPriceHistoryView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        query = PriceHistoryQuerySerializer(data=request.query_params.dict())
        query.is_valid(raise_exception=True)
        params = query.validated_data
        variant = get_object_or_404(Variant, pk=params['variant_id'], ingredient_id=pk)
        market = get_object_or_404(Market, pk=params['market_id'])

        prices = MarketPrice.objects.filter(variant=variant, market=market)
        if 'channel' in params:
            prices = prices.filter(channel=params['channel'])
        if 'from' in params:
            prices = prices.filter(survey_date__gte=params['from'])
        if 'to' in params:
            prices = prices.filter(survey_date__lte=params['to'])

        reference = prices.order_by(*LATEST_OBSERVATION_ORDER).first()
        series = []
        if reference is not None:
            series = comparable_observations(prices, reference).order_by('survey_date')
        return Response({
            'market_id': market.pk,
            'series': MarketPriceHistorySerializer(series, many=True).data,
        })


class IngredientTrendsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        query = PriceDateQuerySerializer(data=request.query_params.dict())
        query.is_valid(raise_exception=True)
        params = query.validated_data
        variant = get_object_or_404(Variant, pk=params['variant_id'], ingredient_id=pk)

        market_prices = MarketPrice.objects.filter(variant=variant)
        trends = PriceTrend.objects.filter(variant=variant)
        if 'channel' in params:
            market_prices = market_prices.filter(channel=params['channel'])
            trends = trends.filter(channel=params['channel'])
        prices = market_prices
        if 'date' in params:
            prices = prices.filter(survey_date=params['date'])
            trends = trends.filter(survey_date=params['date'])

        # 시장 가격이 있으면 같은 날, 유통 구분, 판매 단위의 시세로 직접 계산한다.
        # 공공 등락 API는 날짜가 비는 경우가 있어 시세 평균을 기준으로 삼는다.
        reference = prices.order_by(*LATEST_OBSERVATION_ORDER).first()
        if reference is not None:
            computed = trend_from_prices(
                comparable_observations(market_prices, reference), reference.survey_date,
            )
            if computed is not None:
                return Response({
                    field: computed[field] for field in PriceTrendSerializer.Meta.fields
                })
            trends = comparable_observations(trends, reference).filter(survey_date=reference.survey_date)

        trend = trends.order_by(*LATEST_OBSERVATION_ORDER).first()
        if trend is None:
            return Response(dict.fromkeys(PriceTrendSerializer.Meta.fields))
        return Response(PriceTrendSerializer(trend).data)


class PriceSummaryView(ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = PriceSummarySerializer
    pagination_class = None

    def get_queryset(self):
        # 품목마다 실제 최신 조사일의 가격 한 건을 선택한다.
        latest_price = (
            MarketPrice.objects.filter(variant__ingredient_id=OuterRef('pk'))
            .order_by(*LATEST_OBSERVATION_ORDER).values('pk')[:1]
        )
        latest_prices = (
            Ingredient.objects.annotate(latest_price_id=Subquery(latest_price))
            .values('latest_price_id')
        )
        return (
            MarketPrice.objects.filter(pk__in=Subquery(latest_prices))
            .select_related('variant__ingredient', 'market')
            .order_by('variant__ingredient__name', 'variant__ingredient_id')
        )

    def list(self, request, *args, **kwargs):
        rows = list(self.filter_queryset(self.get_queryset()))
        context = {**self.get_serializer_context(), 'comparison': comparison_stats(rows)}
        return Response(self.get_serializer(rows, many=True, context=context).data)
