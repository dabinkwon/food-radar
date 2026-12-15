from django.contrib import admin
from .models import (
    Ingredient,
    Variant,
    Market,
    MarketPrice,
    PriceTrend,
)


# 식자재 품목 관리
@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    # 목록에 표시할 필드
    list_display = (
        'id',
        'category_code',
        'category_name',
        'item_code',
        'name',
    )

    # 검색 가능한 필드
    search_fields = ('name', 'item_code')

    # 부류별 필터
    list_filter = ('category_name',)


# 품종 및 등급 관리
@admin.register(Variant)
class VariantAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'ingredient',
        'variety_code',
        'variety_name',
        'grade_code',
        'grade_name',
    )

    search_fields = (
        'ingredient__name',
        'variety_name',
    )

    list_filter = ('grade_name',)


# 시장 및 지역 관리
@admin.register(Market)
class MarketAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'market_code',
        'name',
        'region_code',
        'region_name',
    )

    search_fields = ('name', 'market_code')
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
        'price_per_kg',
    )

    # 시장명 및 식자재명으로 검색
    search_fields = (
        'market__name',
        'variant__ingredient__name',
    )

    # 도소매 구분 및 조사일 필터
    list_filter = ('channel', 'survey_date')

    # 최신 조사일 순으로 정렬
    ordering = ('-survey_date',)

    # 페이지당 데이터 표시 개수
    list_per_page = 50

    # 관련 모델을 함께 조회하여 DB 조회 횟수 감소
    list_select_related = (
        'market',
        'variant__ingredient',
    )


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
        'change_1m_pct',
        'change_1y_pct',
    )

    search_fields = (
        'variant__ingredient__name',
    )

    list_filter = ('channel', 'survey_date')
    ordering = ('-survey_date',)
    list_per_page = 50

    list_select_related = (
        'variant__ingredient',
    )