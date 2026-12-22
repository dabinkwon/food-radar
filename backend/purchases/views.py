import re

from django.db.models import Count, Sum
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import PurchasePlan
from .serializers import (
    PurchasePlanCompleteSerializer,
    PurchasePlanCreateSerializer,
    PurchasePlanDetailSerializer,
    PurchasePlanListSerializer,
)
from .receipt import analyze_receipt
from .services import complete_plan, create_plan

MONTH_PATTERN = re.compile(r'^(\d{4})-(0[1-9]|1[0-2])$')


class PurchasePlanViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    permission_classes = [IsAuthenticated]
    pagination_class = None
    lookup_value_regex = r'\d+'
    # 수정은 완료 처리(PATCH)만 허용한다. 삭제는 본인의 계획이면 완료 여부와 상관없이 허용한다.
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']

    def get_queryset(self):
        # 본인 계획만 보이므로 남의 계획은 404가 된다.
        return (
            PurchasePlan.objects.filter(user=self.request.user)
            .select_related('market')
            .prefetch_related('items__variant__ingredient')
        )

    def get_serializer_class(self):
        if self.action == 'list':
            return PurchasePlanListSerializer
        if self.action == 'create':
            return PurchasePlanCreateSerializer
        if self.action == 'partial_update':
            return PurchasePlanCompleteSerializer
        return PurchasePlanDetailSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        plan = create_plan(request.user, serializer.validated_data)
        return Response(
            {
                'id': plan.pk, 'status': plan.status,
                'estimated_total_krw': plan.estimated_total_krw,
            },
            status=status.HTTP_201_CREATED,
        )

    def partial_update(self, request, *args, **kwargs):
        plan = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        plan = complete_plan(plan.pk, request.user, serializer.validated_data)
        return Response({
            'id': plan.pk, 'status': plan.status,
            'purchased_at': plan.purchased_at.isoformat(),
            'actual_total_krw': plan.actual_total_krw,
        })

    def destroy(self, request, *args, **kwargs):
        # 완료한 계획도 지울 수 있다. 지우면 그 지출은 월별 집계에서도 빠진다.
        self.get_object().delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=['get'])
    def summary(self, request):
        """완료 내역을 실제 구매일 기준으로 월별 집계한다."""
        month = request.query_params.get('month', '')
        match = MONTH_PATTERN.match(month)
        if not match:
            raise ValidationError({'month': 'YYYY-MM 형식으로 입력해 주세요.'})
        year, month_number = int(match.group(1)), int(match.group(2))

        plans = self.get_queryset()
        done = plans.filter(
            status=PurchasePlan.Status.COMPLETED,
            purchased_at__year=year, purchased_at__month=month_number,
        ).aggregate(
            actual=Sum('actual_total_krw'), estimated=Sum('estimated_total_krw'),
            count=Count('id'),
        )
        return Response({
            'month': month,
            'actual_spend_krw': done['actual'] or 0,
            'completed_count': done['count'],
            # 화면용 추가 값: 같은 달 완료 건의 예상 지출과 전체 구매 예정 건수
            'estimated_spend_krw': done['estimated'] or 0,
            'pending_count': plans.filter(status=PurchasePlan.Status.PLANNED).count(),
        })

    @action(
        detail=True, methods=['post'], url_path='receipt',
        parser_classes=[MultiPartParser],
    )
    def receipt(self, request, pk=None):
        """영수증 사진을 AI로 읽어 구매일·총액 후보를 돌려준다. 이미지와 결과는 저장하지 않는다."""
        plan = self.get_object()
        if plan.status == PurchasePlan.Status.COMPLETED:
            raise ValidationError({'detail': '이미 완료된 계획은 수정할 수 없습니다.'})

        image = request.FILES.get('image')
        if image is None:
            raise ValidationError({'image': '영수증 이미지를 올려 주세요.'})
        return Response(analyze_receipt(image))
