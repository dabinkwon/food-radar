from django.contrib import admin
from .models import (
    Ingredient,
    Variant,
    Market,
    MarketPrice,
    PriceTrend
)


# 식자재 품목 관리
@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'category_code',
        'item_code',
        'name',
        'category_name'
    )

    search_fields = (
        'name',
        'item_code'
    )

    list_filter = ('category_name',)


# 품종 및 등급 관리
@admin.register(Variant)
class VariantAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'ingredient',
        'variety_name',
        'grade_name'
    )

    search_fields = (
        'ingredient__name',
        'variety_name'
    )

    list_filter = ('grade_name',)


# 시장 정보 관리
@admin.register(Market)
class MarketAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'market_code',
        'name',
        'region_name'
    )

    search_fields = (
        'name',
        'market_code'
    )

    list_filter = ('region_name',)


# 시장별 가격 관리
@admin.register(MarketPrice)
class MarketPriceAdmin(admin.ModelAdmin):
    list_display = (
        'market',
        'variant',
        'survey_date',
        'channel',
        'unit',
        'original_price',
        'price_per_kg'
    )

    search_fields = (
        'market__name',
        'variant__ingredient__name'
    )

    list_filter = (
        'channel',
        'survey_date'
    )

    ordering = ('-survey_date',)
    list_per_page = 50


# 평균 가격 및 등락률 관리
@admin.register(PriceTrend)
class PriceTrendAdmin(admin.ModelAdmin):
    list_display = (
        'variant',
        'survey_date',
        'channel',
        'avg_price_per_kg',
        'change_1d_pct',
        'change_1w_pct',
        'change_1m_pct'
    )

    search_fields = (
        'variant__ingredient__name',
    )

    list_filter = (
        'channel',
        'survey_date'
    )

    ordering = ('-survey_date',)
    list_per_page = 50