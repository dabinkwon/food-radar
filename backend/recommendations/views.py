from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import RecommendationRequestSerializer
from .services import recommend


class RecommendationView(APIView):
    # 공개 API라서 만료·삭제된 토큰이 헤더에 있어도 401로 막지 않는다.
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RecommendationRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(recommend(serializer.validated_data))
