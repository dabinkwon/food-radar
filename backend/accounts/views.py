from dj_rest_auth.registration.views import RegisterView
from dj_rest_auth.views import LoginView, UserDetailsView
from django.db import IntegrityError, transaction
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import User
from .serializers import RegistrationResultSerializer


class AccountRegisterView(RegisterView):
    authentication_classes = ()

    def perform_create(self, serializer):
        # 가입은 계정 생성까지만 처리하고 로그인에서 토큰을 발급한다.
        try:
            with transaction.atomic():
                return serializer.save(self.request)
        except IntegrityError:
            if User.objects.filter(username=serializer.validated_data['username']).exists():
                raise ValidationError({'username': '이미 사용 중인 아이디입니다.'}) from None
            raise

    def get_response_data(self, user):
        return RegistrationResultSerializer(user).data


class AccountLoginView(LoginView):
    authentication_classes = ()


class AccountLogoutView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request):
        # 재로그인으로 새 토큰이 발급됐더라도 이 요청에 사용된 토큰만 삭제한다.
        request.auth.delete()
        return Response({'detail': '로그아웃했습니다.'})


class ProfileView(UserDetailsView):
    http_method_names = ['get', 'head', 'patch', 'options']
