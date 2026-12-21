from django.contrib.auth import get_user_model
from rest_framework import serializers

from ingredients.models import Market

from .models import Comment, Post


class PostListQuerySerializer(serializers.Serializer):
    market_id = serializers.IntegerField(min_value=1, required=False)


class PostListSerializer(serializers.ModelSerializer):
    author_nickname = serializers.CharField(source='author.nickname', read_only=True)
    market_name = serializers.CharField(source='market.name', read_only=True, allow_null=True)
    comment_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Post
        fields = ('id', 'title', 'author_nickname', 'market_name', 'comment_count', 'created_at')


class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = get_user_model()
        fields = ('id', 'nickname')


class MarketTagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Market
        fields = ('id', 'name')


class CommentSerializer(serializers.ModelSerializer):
    author_id = serializers.IntegerField(read_only=True)
    author_nickname = serializers.CharField(source='author.nickname', read_only=True)

    class Meta:
        model = Comment
        fields = ('id', 'content', 'author_id', 'author_nickname', 'created_at')


class PostDetailSerializer(serializers.ModelSerializer):
    author = AuthorSerializer(read_only=True)
    market = MarketTagSerializer(read_only=True, allow_null=True)
    comments = CommentSerializer(many=True, read_only=True)

    class Meta:
        model = Post
        fields = ('id', 'title', 'content', 'author', 'market', 'created_at', 'updated_at', 'comments')


class PostCreateSerializer(serializers.ModelSerializer):
    market_id = serializers.PrimaryKeyRelatedField(
        source='market', queryset=Market.objects.all(), required=False, allow_null=True,
        pk_field=serializers.IntegerField(min_value=1),
    )

    class Meta:
        model = Post
        fields = ('id', 'title', 'content', 'market_id', 'created_at')


class PostUpdateSerializer(PostCreateSerializer):
    class Meta(PostCreateSerializer.Meta):
        fields = ('id', 'title', 'content', 'market_id', 'updated_at')

    def update(self, instance, validated_data):
        # PATCH 요청에 들어온 필드만 저장한다.
        if validated_data:
            for field, value in validated_data.items():
                setattr(instance, field, value)
            instance.save(update_fields=[*validated_data, 'updated_at'])
        return instance
