from django.contrib import admin

from .models import PurchasePlan, PurchasePlanItem


class PurchasePlanItemInline(admin.TabularInline):
    model = PurchasePlanItem
    extra = 0


@admin.register(PurchasePlan)
class PurchasePlanAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'market', 'status', 'estimated_total_krw', 'actual_total_krw', 'created_at')
    list_filter = ('status',)
    inlines = [PurchasePlanItemInline]
