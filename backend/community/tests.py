from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from ingredients.models import Market

from .models import Comment, Post


class CommunityAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        user_model = get_user_model()
        cls.author = user_model.objects.create_user(username='owner', nickname='경동상인')
        cls.reader = user_model.objects.create_user(username='reader', nickname='장바구니')
        cls.author_token = Token.objects.create(user=cls.author)
        cls.reader_token = Token.objects.create(user=cls.reader)
        cls.market = Market.objects.create(
            market_code='0110212', name='경동', region_code='1101', region_name='서울',
        )
        cls.post = Post.objects.create(
            author=cls.author, market=cls.market, title='오늘의 장보기', content='경동 시장 소식입니다.',
        )
        cls.other_post = Post.objects.create(
            author=cls.reader, title='태그 없이 작성', content='공용 이야기입니다.',
        )
        cls.comment = Comment.objects.create(
            post=cls.post, author=cls.reader, content='공유 감사합니다.',
        )

    def authenticate(self, token):
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token.key}')

    def test_public_list_is_paginated_newest_first(self):
        url = reverse('community:post-list')
        for index in range(9):
            Post.objects.create(author=self.reader, title=f'글 {index}', content='본문')

        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(set(data), {'count', 'next', 'previous', 'results'})
        self.assertEqual(data['count'], 11)
        self.assertEqual(len(data['results']), 10)
        self.assertEqual(data['results'][0]['title'], '글 8')
        self.assertIsNone(data['previous'])
        self.assertIn('page=2', data['next'])

        second = self.client.get(url, {'page': 2})
        self.assertEqual(second.status_code, 200)
        result = second.json()['results'][0]
        self.assertEqual(result, {
            'id': self.post.pk, 'title': self.post.title, 'author_nickname': self.author.nickname,
            'market_name': self.market.name, 'comment_count': 1, 'created_at': result['created_at'],
        })
        self.assertEqual(self.client.get(url, {'page': 3}).status_code, 404)

    def test_market_filter_and_invalid_query(self):
        url = reverse('community:post-list')
        response = self.client.get(url, {'market_id': self.market.pk})
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item['id'] for item in response.json()['results']], [self.post.pk])
        self.assertEqual(self.client.get(url, {'market_id': 99999}).json()['results'], [])
        invalid = self.client.get(url, {'market_id': '경동'})
        self.assertEqual(invalid.status_code, 400)
        self.assertIn('market_id', invalid.json())

    def test_public_detail_returns_market_author_and_comments(self):
        second = Comment.objects.create(post=self.post, author=self.author, content='답글입니다.')
        response = self.client.get(reverse('community:post-detail', args=[self.post.pk]))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(set(data), {
            'id', 'title', 'content', 'author', 'market', 'created_at', 'updated_at', 'comments',
        })
        self.assertEqual(data['content'], self.post.content)
        self.assertEqual(data['author'], {'id': self.author.pk, 'nickname': self.author.nickname})
        self.assertEqual(data['market'], {'id': self.market.pk, 'name': self.market.name})
        self.assertEqual([comment['id'] for comment in data['comments']], [self.comment.pk, second.pk])
        self.assertEqual(data['comments'][0]['author_nickname'], self.reader.nickname)
        self.assertEqual(data['comments'][0]['author_id'], self.reader.pk)
        self.assertEqual(data['comments'][1]['author_id'], self.author.pk)
        self.assertEqual(set(data['comments'][0]), {'id', 'content', 'author_id', 'author_nickname', 'created_at'})

        untagged = self.client.get(reverse('community:post-detail', args=[self.other_post.pk]))
        self.assertIsNone(untagged.json()['market'])
        self.assertEqual(untagged.json()['comments'], [])
        self.assertEqual(self.client.get(reverse('community:post-detail', args=[99999])).status_code, 404)

    def test_write_requests_require_token_authentication(self):
        posts = reverse('community:post-list')
        post = reverse('community:post-detail', args=[self.post.pk])
        replies = reverse('community:comment-create', args=[self.post.pk])
        reply = reverse('community:comment-delete', args=[self.post.pk, self.comment.pk])
        requests = (
            (self.client.post, posts), (self.client.patch, post), (self.client.delete, post),
            (self.client.post, replies), (self.client.delete, reply),
        )
        for request, url in requests:
            with self.subTest(request=request.__name__, url=url):
                self.assertEqual(request(url).status_code, 401)

    def test_create_post_with_market_uses_authenticated_author(self):
        self.authenticate(self.author_token)
        response = self.client.post(reverse('community:post-list'), {
            'title': '새 게시글', 'content': '본문', 'market_id': self.market.pk, 'author': self.reader.pk,
        }, format='json')
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(set(data), {'id', 'title', 'content', 'market_id', 'created_at'})
        self.assertEqual(data['market_id'], self.market.pk)
        self.assertEqual(Post.objects.get(pk=data['id']).author_id, self.author.pk)

    def test_create_post_accepts_omitted_tag_and_rejects_invalid_input(self):
        self.authenticate(self.author_token)
        url = reverse('community:post-list')
        payload = {'title': '새 게시글', 'content': '본문'}
        response = self.client.post(url, payload, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertIsNone(response.json()['market_id'])

        for changes, field in (
            ({'title': ' '}, 'title'), ({'title': '가' * 201}, 'title'),
            ({'content': ' '}, 'content'), ({'market_id': 99999}, 'market_id'),
            ({'market_id': self.market.pk + 0.5}, 'market_id'),
        ):
            with self.subTest(field=field):
                invalid = self.client.post(url, payload | changes, format='json')
                self.assertEqual(invalid.status_code, 400)
                self.assertIn(field, invalid.json())

    def test_author_can_patch_post_and_remove_market_tag(self):
        self.authenticate(self.author_token)
        url = reverse('community:post-detail', args=[self.post.pk])
        response = self.client.patch(url, {'title': '수정한 제목', 'market_id': None}, format='json')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(set(data), {'id', 'title', 'content', 'market_id', 'updated_at'})
        self.assertEqual(data['title'], '수정한 제목')
        self.assertEqual(data['content'], self.post.content)
        self.assertIsNone(data['market_id'])
        self.assertEqual(self.client.put(url, {'title': '새 제목'}, format='json').status_code, 405)

    def test_other_user_cannot_modify_or_delete_post(self):
        self.authenticate(self.reader_token)
        url = reverse('community:post-detail', args=[self.post.pk])
        self.assertEqual(self.client.patch(url, {'title': '다른 제목'}, format='json').status_code, 403)
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.assertEqual(Post.objects.get(pk=self.post.pk).title, self.post.title)

    def test_delete_post_also_deletes_comments(self):
        self.authenticate(self.author_token)
        response = self.client.delete(reverse('community:post-detail', args=[self.post.pk]))
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Post.objects.filter(pk=self.post.pk).exists())
        self.assertFalse(Comment.objects.filter(pk=self.comment.pk).exists())

    def test_deleted_market_clears_tag_without_deleting_post(self):
        self.market.delete()
        response = self.client.get(reverse('community:post-detail', args=[self.post.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()['market'])

    def test_comment_uses_post_in_path_and_authenticated_author(self):
        self.authenticate(self.author_token)
        url = reverse('community:comment-create', args=[self.other_post.pk])
        response = self.client.post(url, {
            'content': '확인했습니다.', 'author': self.reader.pk, 'author_id': self.reader.pk, 'post': self.post.pk,
        }, format='json')
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(set(data), {'id', 'content', 'author_id', 'author_nickname', 'created_at'})
        self.assertEqual(data['author_id'], self.author.pk)
        self.assertEqual(data['author_nickname'], self.author.nickname)
        self.assertEqual(Comment.objects.get(pk=data['id']).post_id, self.other_post.pk)

        invalid = self.client.post(url, {'content': ' '}, format='json')
        self.assertEqual(invalid.status_code, 400)
        self.assertIn('content', invalid.json())
        missing = reverse('community:comment-create', args=[99999])
        self.assertEqual(self.client.post(missing, {'content': '댓글'}, format='json').status_code, 404)

    def test_comment_delete_requires_ownership_and_matching_post(self):
        url = reverse('community:comment-delete', args=[self.post.pk, self.comment.pk])
        self.authenticate(self.author_token)
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.assertTrue(Comment.objects.filter(pk=self.comment.pk).exists())

        self.authenticate(self.reader_token)
        wrong_post = reverse('community:comment-delete', args=[self.other_post.pk, self.comment.pk])
        self.assertEqual(self.client.delete(wrong_post).status_code, 404)
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.delete(url).status_code, 404)

    def test_comment_update_requires_ownership_and_only_changes_content(self):
        url = reverse('community:comment-delete', args=[self.post.pk, self.comment.pk])
        self.authenticate(self.author_token)
        self.assertEqual(self.client.patch(url, {'content': '남의 댓글'}, format='json').status_code, 403)

        self.authenticate(self.reader_token)
        wrong_post = reverse('community:comment-delete', args=[self.other_post.pk, self.comment.pk])
        self.assertEqual(self.client.patch(wrong_post, {'content': '수정'}, format='json').status_code, 404)
        self.assertEqual(self.client.patch(url, {'content': '  '}, format='json').status_code, 400)
        response = self.client.patch(url, {'content': '수정한 댓글', 'author_id': self.author.pk}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['content'], '수정한 댓글')
        self.assertEqual(response.json()['author_id'], self.reader.pk)
        self.comment.refresh_from_db()
        self.assertEqual(self.comment.content, '수정한 댓글')
