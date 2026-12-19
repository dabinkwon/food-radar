from django.urls import path

from .views import CommentCreateView, CommentDeleteView, PostViewSet


app_name = 'community'

urlpatterns = [
    path('posts/', PostViewSet.as_view({'get': 'list', 'post': 'create'}), name='post-list'),
    path(
        'posts/<int:pk>/',
        PostViewSet.as_view({'get': 'retrieve', 'patch': 'partial_update', 'delete': 'destroy'}),
        name='post-detail',
    ),
    path('posts/<int:post_id>/comments/', CommentCreateView.as_view(), name='comment-create'),
    path(
        'posts/<int:post_id>/comments/<int:pk>/', CommentDeleteView.as_view(), name='comment-delete',
    ),
]
