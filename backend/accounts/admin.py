from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('추가 회원 정보', {
            'fields': ('nickname', 'store_name')
        }),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ('추가 회원 정보', {
            'fields': ('nickname', 'store_name')
        }),
    )

    list_display = (
        'username',
        'nickname',
        'store_name',
        'is_staff',
    )

    
admin.site.register(User, CustomUserAdmin)
