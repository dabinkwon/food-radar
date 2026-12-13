from django.db import models
from django.core.validators import MinValueValidator


# 가격 조사 구분
class PriceChannel(models.TextChoices):
    WHOLESALE = 'wholesale', '도매'
    RETAIL = 'retail', '소매'

# 식자재 기본 품목
class Ingredient(models.Model):
    category_code = models.CharField(max_length=20)
    category_name = models.CharField(max_length=50)

    item_code = models.CharField(max_length=20)
    name = models.CharField(max_length=100)

    class Meta:
        # 동일 부류의 품목 중복 저장 방지
        constraints = [
            models.UniqueConstraint(
                fields=['category_code', 'item_code'],
                name='unique_ingredient_code'
            )
        ]

    def __str__(self):
        return self.name


# 식자재 품종 및 등급
class Variant(models.Model):
    ingredient = models.ForeignKey(
        Ingredient,
        on_delete=models.CASCADE,
        related_name='variants'
    )

    variety_code = models.CharField(max_length=20)
    variety_name = models.CharField(max_length=100)

    grade_code = models.CharField(max_length=20)
    grade_name = models.CharField(max_length=50)

    class Meta:
        # 같은 품목의 동일 품종·등급 중복 방지
        constraints = [
            models.UniqueConstraint(
                fields=[
                    'ingredient',
                    'variety_code',
                    'grade_code'
                ],
                name='unique_ingredient_variant'
            )
        ]

    def __str__(self):
        return (
            f'{self.ingredient.name} '
            f'{self.variety_name} ({self.grade_name})'
        )


# 시장 및 지역 정보
class Market(models.Model):
    market_code = models.CharField(
        max_length=20,
        unique=True
    )

    name = models.CharField(max_length=100)

    region_code = models.CharField(max_length=20)
    region_name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


# 날짜별 시장 가격 정보
class MarketPrice(models.Model):
    market = models.ForeignKey(
        Market,
        on_delete=models.CASCADE,
        related_name='prices'
    )

    variant = models.ForeignKey(
        Variant,
        on_delete=models.CASCADE,
        related_name='market_prices'
    )

    # 조사일 및 도소매 구분
    survey_date = models.DateField()
    channel = models.CharField(
        max_length=10,
        choices=PriceChannel.choices
    )

    # 공공데이터 원본 단위 및 가격
    unit = models.CharField(max_length=50)

    unit_size = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        null=True,
        blank=True
    )

    original_price = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    # kg당 환산 가격 (환산 불가능하면 NULL)
    price_per_kg = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)]
    )

    class Meta:
        # 동일 조사 기준 및 단위의 가격 중복 방지
        constraints = [
            models.UniqueConstraint(
                fields=[
                    'market',
                    'variant',
                    'survey_date',
                    'channel',
                    'unit'
                ],
                name='unique_market_price'
            )
        ]

        # 가격 조회 속도 개선
        indexes = [
            models.Index(
                fields=[
                    'variant',
                    'survey_date',
                    'channel'
                ]
            ),
            models.Index(
                fields=[
                    'market',
                    'survey_date',
                    'channel'
                ]
            ),
        ]

        # 최신 조사일부터 조회
        ordering = ['-survey_date']

    def __str__(self):
        return (
            f'{self.market.name} - '
            f'{self.variant} - {self.survey_date}'
        )


# 품종 및 등급별 평균 가격과 등락률
class PriceTrend(models.Model):
    variant = models.ForeignKey(
        Variant,
        on_delete=models.CASCADE,
        related_name='price_trends'
    )

    # 조사일 및 도소매 구분
    survey_date = models.DateField()

    channel = models.CharField(
        max_length=10,
        choices=PriceChannel.choices
    )

    # 원본 가격 단위
    unit = models.CharField(max_length=50)

    unit_size = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        null=True,
        blank=True
    )

    # 원본 평균 가격
    average_price = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    # kg당 평균 가격
    avg_price_per_kg = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)]
    )

    # 전일 대비 등락률
    change_1d_pct = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )

    # 전주 대비 등락률
    change_1w_pct = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )

    # 전월 대비 등락률
    change_1m_pct = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )

    # 전년 대비 등락률
    change_1y_pct = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )

    class Meta:
        # 동일 조사 기준 및 단위의 등락 정보 중복 방지
        constraints = [
            models.UniqueConstraint(
                fields=[
                    'variant',
                    'survey_date',
                    'channel',
                    'unit'
                ],
                name='unique_price_trend'
            )
        ]

        indexes = [
            models.Index(
                fields=[
                    'variant',
                    'survey_date',
                    'channel'
                ]
            )
        ]

        ordering = ['-survey_date']

    def __str__(self):
        return f'{self.variant} - {self.survey_date}'
