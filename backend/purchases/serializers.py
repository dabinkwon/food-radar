from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from ingredients.models import Market, PriceChannel, Variant

from .models import PurchasePlan, PurchasePlanItem

MAX_ITEMS = 30


class PlanItemInputSerializer(serializers.Serializer):
    variant_id = serializers.IntegerField(min_value=1)
    quantity_kg = serializers.DecimalField(
        max_digits=9, decimal_places=3, min_value=Decimal('0.001'), coerce_to_string=False,
    )


class PurchasePlanCreateSerializer(serializers.Serializer):
    market_id = serializers.IntegerField(min_value=1)
    survey_date = serializers.DateField(input_formats=['%Y-%m-%d'])
    channel = serializers.ChoiceField(choices=PriceChannel.choices, default=PriceChannel.RETAIL)
    # 추천 요청과 맞추려고 받지만, 지역은 시장에서 정해지므로 저장하지 않는다.
    region_code = serializers.CharField(max_length=100, required=False)
    budget_krw = serializers.IntegerField(min_value=0, required=False, allow_null=True)
    items = PlanItemInputSerializer(many=True, allow_empty=False, max_length=MAX_ITEMS)
    transport_cost_krw = serializers.IntegerField(min_value=0, default=0)
    # 서버가 다시 계산한 값과 비교하는 데에만 쓴다.
    estimated_total_krw = serializers.IntegerField(min_value=0, required=False)

    def validate_market_id(self, market_id):
        if not Market.objects.filter(pk=market_id).exists():
            raise serializers.ValidationError('존재하지 않는 시장입니다.')
        return market_id

    def validate_items(self, items):
        variant_ids = [item['variant_id'] for item in items]
        if len(set(variant_ids)) != len(variant_ids):
            raise serializers.ValidationError('같은 품종을 중복해서 보낼 수 없습니다.')
        existing = set(Variant.objects.filter(pk__in=variant_ids).values_list('pk', flat=True))
        unknown = sorted(set(variant_ids) - existing)
        if unknown:
            raise serializers.ValidationError(f'존재하지 않는 품종입니다: {unknown}')
        return items

    def validate(self, attrs):
        region = attrs.get('region_code')
        if region:
            market = Market.objects.get(pk=attrs['market_id'])
            if region not in (market.region_code, market.region_name):
                raise serializers.ValidationError(
                    {'region_code': '선택한 시장이 해당 지역에 있지 않습니다.'}
                )
        return attrs


class PurchasePlanCompleteSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=[PurchasePlan.Status.COMPLETED])
    purchased_at = serializers.DateField(input_formats=['%Y-%m-%d'])
    actual_total_krw = serializers.IntegerField(min_value=0, max_value=2_000_000_000)

    def validate_purchased_at(self, purchased_at):
        if purchased_at > timezone.localdate():
            raise serializers.ValidationError('구매일은 오늘보다 늦을 수 없습니다.')
        return purchased_at


class PurchasePlanItemSerializer(serializers.ModelSerializer):
    ingredient_name = serializers.CharField(source='variant.ingredient.name', read_only=True)
    variety_name = serializers.CharField(source='variant.variety_name', read_only=True)
    grade_name = serializers.CharField(source='variant.grade_name', read_only=True)

    class Meta:
        model = PurchasePlanItem
        fields = (
            'variant_id', 'ingredient_name', 'variety_name', 'grade_name',
            'quantity_kg', 'price_per_kg', 'line_total_krw',
        )


class PurchasePlanListSerializer(serializers.ModelSerializer):
    market_name = serializers.CharField(source='market.name', read_only=True)
    # 목록에서 "양파 외 2품목"처럼 보여 주기 위한 품목명 (저장 순서)
    item_names = serializers.SerializerMethodField()

    def get_item_names(self, plan):
        return [item.variant.ingredient.name for item in plan.items.all()]

    class Meta:
        model = PurchasePlan
        fields = (
            'id', 'market_id', 'market_name', 'status', 'survey_date',
            'estimated_total_krw', 'actual_total_krw', 'created_at', 'purchased_at',
            'item_names',
        )


class PurchasePlanDetailSerializer(serializers.ModelSerializer):
    market_name = serializers.CharField(source='market.name', read_only=True)
    region_name = serializers.CharField(source='market.region_name', read_only=True)
    items = PurchasePlanItemSerializer(many=True, read_only=True)

    class Meta:
        model = PurchasePlan
        fields = (
            'id', 'market_id', 'market_name', 'region_name', 'status', 'survey_date', 'channel',
            'budget_krw', 'items', 'estimated_subtotal_krw',
            'estimated_transport_krw', 'estimated_total_krw',
            'purchased_at', 'actual_total_krw', 'created_at',
        )
