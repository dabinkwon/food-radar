from dj_rest_auth.registration.serializers import RegisterSerializer
from dj_rest_auth.serializers import LoginSerializer
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import User


class AccountLoginSerializer(LoginSerializer):
    username = serializers.CharField(max_length=150)
    email = None
    password = serializers.CharField(trim_whitespace=False, write_only=True)


class AccountRegisterSerializer(RegisterSerializer):
    email = None
    password1 = serializers.CharField(trim_whitespace=False, write_only=True)
    password2 = serializers.CharField(trim_whitespace=False, write_only=True)
    nickname = serializers.CharField(max_length=30)
    store_name = serializers.CharField(max_length=100, required=False, allow_blank=True)

    def validate_username(self, username):
        username = User.normalize_username(username)
        self.fields['username'].run_validators(username)
        return super().validate_username(username)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        validate_password(attrs['password1'], user=User(username=attrs['username']))
        return attrs

    def save(self, request):
        # 아이디 기반 가입에서는 이메일 확인 및 세션 설정 흐름이 필요 없다.
        return User.objects.create_user(
            username=self.validated_data['username'],
            password=self.validated_data['password1'],
            nickname=self.validated_data['nickname'],
            store_name=self.validated_data.get('store_name', ''),
        )


class RegistrationResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username', 'nickname', 'store_name')


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username', 'nickname', 'store_name', 'date_joined')
        read_only_fields = ('id', 'username', 'date_joined')

    def update(self, instance, validated_data):
        # 이번 요청으로 전달된 프로필 필드만 저장한다.
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if validated_data:
            instance.save(update_fields=validated_data.keys())
        return instance
