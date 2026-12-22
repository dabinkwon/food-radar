from django.db.models import Count, Prefetch
from rest_framework.generics import CreateAPIView, RetrieveUpdateDestroyAPIView, get_object_or_404
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import SAFE_METHODS, IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.viewsets import ModelViewSet

from .models import Comment, Post
from .serializers import (
    CommentSerializer,
    PostCreateSerializer,
    PostDetailSerializer,
    PostListQuerySerializer,
    PostListSerializer,
    PostUpdateSerializer,
)


class IsAuthorOrReadOnly(IsAuthenticatedOrReadOnly):
    def has_object_permission(self, request, view, obj):
        return request.method in SAFE_METHODS or obj.author_id == request.user.pk


class PostPagination(PageNumberPagination):
    page_size = 10


class PostViewSet(ModelViewSet):
    permission_classes = (IsAuthorOrReadOnly,)
    pagination_class = PostPagination
    serializer_class = PostDetailSerializer

    def get_serializer_class(self):
        return {
            'list': PostListSerializer,
            'create': PostCreateSerializer,
            'partial_update': PostUpdateSerializer,
        }.get(self.action, self.serializer_class)

    def get_queryset(self):
        posts = Post.objects.all()
        if self.action == 'list':
            query = PostListQuerySerializer(data=self.request.query_params.dict())
            query.is_valid(raise_exception=True)
            if 'market_id' in query.validated_data:
                posts = posts.filter(market_id=query.validated_data['market_id'])
            # 목록에서 댓글 본문 대신 집계된 개수만 사용한다.
            return posts.select_related('author', 'market').annotate(
                comment_count=Count('comments'),
            ).order_by('-created_at', '-pk')
        if self.action == 'retrieve':
            return posts.select_related('author', 'market').prefetch_related(
                Prefetch('comments', queryset=Comment.objects.select_related('author')),
            )
        return posts

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)


class CommentCreateView(CreateAPIView):
    permission_classes = (IsAuthenticated,)
    serializer_class = CommentSerializer

    def perform_create(self, serializer):
        post = get_object_or_404(Post.objects.only('pk'), pk=self.kwargs['post_id'])
        serializer.save(post=post, author=self.request.user)


class CommentDeleteView(RetrieveUpdateDestroyAPIView):
    """댓글 수정(PATCH)과 삭제(DELETE). 작성자만 가능하다."""
    permission_classes = (IsAuthorOrReadOnly,)
    serializer_class = CommentSerializer
    http_method_names = ['patch', 'delete', 'options']

    def get_queryset(self):
        # 경로의 게시글에 속한 댓글에만 삭제를 허용한다.
        return Comment.objects.filter(post_id=self.kwargs['post_id'])
