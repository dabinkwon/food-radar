from decimal import ROUND_HALF_UP

from rest_framework import serializers

from .models import Ingredient, Market, MarketPrice, PriceChannel, PriceTrend, Variant


class MarketSerializer(serializers.ModelSerializer):
    class Meta:
        model = Market
        fields = ('id', 'name', 'region_code', 'region_name')


class IngredientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ingredient
        fields = ('id', 'name')


class VariantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Variant
        fields = ('id', 'variety_name', 'grade_name')


class IngredientDetailSerializer(IngredientSerializer):
    variants = VariantSerializer(many=True, read_only=True)

    class Meta(IngredientSerializer.Meta):
        fields = (*IngredientSerializer.Meta.fields, 'variants')


class MarketPriceSerializer(serializers.ModelSerializer):
    market_name = serializers.CharField(source='market.name', read_only=True)
    prev_price_per_kg = serializers.DecimalField(
        max_digits=14, decimal_places=2, read_only=True, allow_null=True
    )
    change_1d_pct = serializers.DecimalField(
        max_digits=None,
        decimal_places=2,
        read_only=True,
        allow_null=True,
        rounding=ROUND_HALF_UP,
    )

    class Meta:
        model = MarketPrice
        fields = (
            'market_id', 'market_name', 'price_per_kg', 'prev_price_per_kg', 'change_1d_pct',
        )


class MarketPriceHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = MarketPrice
        fields = ('survey_date', 'price_per_kg')


class PriceTrendSerializer(serializers.ModelSerializer):
    class Meta:
        model = PriceTrend
        fields = (
            'survey_date', 'avg_price_per_kg', 'change_1d_pct', 'change_1w_pct', 'change_1m_pct',
        )


class PriceSummarySerializer(serializers.ModelSerializer):
    ingredient_id = serializers.IntegerField(source='variant.ingredient_id', read_only=True)
    ingredient_name = serializers.CharField(source='variant.ingredient.name', read_only=True)
    market_name = serializers.CharField(source='market.name', read_only=True)

    class Meta:
        model = MarketPrice
        fields = (
            'ingredient_id', 'ingredient_name', 'variant_id',
            'market_name', 'survey_date', 'price_per_kg',
        )


class SurveyDateField(serializers.DateField):
    def to_internal_value(self, value):
        date = super().to_internal_value(value)
        if value != date.isoformat():
            self.fail('invalid', format='YYYY-MM-DD')
        return date


class VariantQuerySerializer(serializers.Serializer):
    variant_id = serializers.IntegerField(min_value=1)
    channel = serializers.ChoiceField(choices=PriceChannel.choices, required=False)


class PriceDateQuerySerializer(VariantQuerySerializer):
    date = SurveyDateField(required=False)


class MarketPriceQuerySerializer(PriceDateQuerySerializer):
    market_id = serializers.IntegerField(min_value=1, required=False)
    region = serializers.CharField(max_length=100, required=False)


class PriceHistoryQuerySerializer(VariantQuerySerializer):
    market_id = serializers.IntegerField(min_value=1)
    to = SurveyDateField(required=False)

    def get_fields(self):
        fields = super().get_fields()
        fields['from'] = SurveyDateField(required=False)
        return fields

    def validate(self, attrs):
        start = attrs.get('from')
        end = attrs.get('to')
        if start and end and start > end:
            raise serializers.ValidationError({'to': '종료일은 시작일과 같거나 이후여야 합니다.'})
        return attrs
