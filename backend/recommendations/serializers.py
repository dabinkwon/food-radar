from decimal import Decimal

from rest_framework import serializers

from ingredients.models import Market, PriceChannel, Variant
from ingredients.services.targets import SEOUL_REGION_CODE

MAX_ITEMS = 30


class RecommendationItemSerializer(serializers.Serializer):
    variant_id = serializers.IntegerField(min_value=1)
    quantity_kg = serializers.DecimalField(
        max_digits=9, decimal_places=3, min_value=Decimal('0.001'), coerce_to_string=False,
    )


class TransportCostSerializer(serializers.Serializer):
    market_id = serializers.IntegerField(min_value=1)
    cost_krw = serializers.IntegerField(min_value=0)


class RecommendationRequestSerializer(serializers.Serializer):
    survey_date = serializers.DateField(required=False, input_formats=['%Y-%m-%d'])
    channel = serializers.ChoiceField(choices=PriceChannel.choices, default=PriceChannel.RETAIL)
    # 수집한 시장이 서울뿐이라 생략하면 서울로 본다.
    region_code = serializers.CharField(max_length=100, default=SEOUL_REGION_CODE)
    budget_krw = serializers.IntegerField(min_value=0, required=False, allow_null=True)
    items = RecommendationItemSerializer(many=True, allow_empty=False, max_length=MAX_ITEMS)
    transport_costs = TransportCostSerializer(many=True, required=False)

    def validate_items(self, items):
        variant_ids = [item['variant_id'] for item in items]
        if len(set(variant_ids)) != len(variant_ids):
            raise serializers.ValidationError('같은 품종을 중복해서 보낼 수 없습니다.')
        existing = set(Variant.objects.filter(pk__in=variant_ids).values_list('pk', flat=True))
        unknown = sorted(set(variant_ids) - existing)
        if unknown:
            raise serializers.ValidationError(f'존재하지 않는 품종입니다: {unknown}')
        return items

    def validate_transport_costs(self, transport_costs):
        market_ids = [t['market_id'] for t in transport_costs]
        if len(set(market_ids)) != len(market_ids):
            raise serializers.ValidationError('같은 시장의 운송비를 중복해서 보낼 수 없습니다.')
        existing = set(Market.objects.filter(pk__in=market_ids).values_list('pk', flat=True))
        unknown = sorted(set(market_ids) - existing)
        if unknown:
            raise serializers.ValidationError(f'존재하지 않는 시장입니다: {unknown}')
        return transport_costs
