from django.conf import settings
from django.db import models
from django.db.models import Q

from ingredients.models import PriceChannel


# 사용자가 추천 결과에서 저장한 구매 계획
class PurchasePlan(models.Model):
    class Status(models.TextChoices):
        PLANNED = 'planned', '구매 예정'
        COMPLETED = 'completed', '구매 완료'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='purchase_plans',
    )

    # 계획이 남아 있는 동안 시장이 지워져 내역이 깨지지 않도록 보호
    market = models.ForeignKey(
        'ingredients.Market',
        on_delete=models.PROTECT,
        related_name='purchase_plans',
    )

    # 단가를 가져온 조사일과 채널
    survey_date = models.DateField()
    channel = models.CharField(max_length=10, choices=PriceChannel.choices)

    budget_krw = models.PositiveIntegerField(null=True, blank=True)

    # 저장 당시 예상 비용
    estimated_subtotal_krw = models.PositiveIntegerField()
    estimated_transport_krw = models.PositiveIntegerField(default=0)
    estimated_total_krw = models.PositiveIntegerField()

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PLANNED,
    )

    # 구매 완료 시 기록
    purchased_at = models.DateField(null=True, blank=True)
    actual_total_krw = models.PositiveIntegerField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']

        constraints = [
            # 완료된 계획에는 구매일과 실제 지출이 반드시 있어야 한다.
            models.CheckConstraint(
                condition=Q(status='planned') | Q(
                    purchased_at__isnull=False,
                    actual_total_krw__isnull=False,
                ),
                name='completed_plan_has_actual_spend',
            ),
        ]

        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['user', 'purchased_at']),
        ]

    def __str__(self):
        return f'{self.user_id} - {self.market} - {self.survey_date}'


# 구매 계획에 담긴 품종별 수량과 저장 당시 단가
class PurchasePlanItem(models.Model):
    plan = models.ForeignKey(
        PurchasePlan,
        on_delete=models.CASCADE,
        related_name='items',
    )

    variant = models.ForeignKey(
        'ingredients.Variant',
        on_delete=models.PROTECT,
        related_name='purchase_plan_items',
    )

    quantity_kg = models.DecimalField(max_digits=9, decimal_places=3)

    # 저장 시점의 kg당 단가. 이후 시세가 바뀌어도 유지된다.
    price_per_kg = models.DecimalField(max_digits=14, decimal_places=2)
    line_total_krw = models.PositiveIntegerField()

    class Meta:
        ordering = ['id']

        constraints = [
            models.UniqueConstraint(
                fields=['plan', 'variant'],
                name='unique_plan_variant',
            ),
        ]

    def __str__(self):
        return f'{self.plan_id} - {self.variant}'
