import io
import json
from datetime import date, timedelta
from unittest import mock

import requests
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone
from PIL import Image

from . import receipt
from .models import PurchasePlan
from .tests import BASE, PurchasePlanTestCase

PATCH_POST = 'purchases.receipt.requests.post'


def image_bytes(fmt='PNG', size=(200, 100)):
    buffer = io.BytesIO()
    Image.new('RGB', size, 'white').save(buffer, fmt)
    return buffer.getvalue()


def gms_response(content, status_code=200):
    response = mock.Mock(status_code=status_code)
    response.json.return_value = {'choices': [{'message': {'content': content}}]}
    if status_code >= 400:
        response.raise_for_status.side_effect = requests.HTTPError('error')
    return response


def good_content(**overrides):
    return json.dumps({
        'purchased_at': '2026-12-14', 'total_krw': 98150, 'store_name': '테스트상회',
        'items': [{'name': '감자', 'amount_krw': 35000}, {'name': '양파', 'amount_krw': 49000}],
    } | overrides)


@override_settings(GMS_API_KEY='test-key', GMS_BASE_URL='https://gms.example/v1', GMS_RECEIPT_MODEL='test-model')
class ReceiptApiTests(PurchasePlanTestCase):
    def upload(self, plan, data=None, name='r.png', content_type='image/png', token=None, field='image'):
        files = {} if data is None else {field: SimpleUploadedFile(name, data, content_type=content_type)}
        return self.client.post(f'{BASE}{plan.pk}/receipt/', files, **self.auth(token))

    def test_requires_login(self):
        plan = self.make_plan()
        self.assertEqual(self.client.post(f'{BASE}{plan.pk}/receipt/').status_code, 401)

    def test_returns_parsed_receipt_and_stores_nothing(self):
        plan = self.make_plan()
        with mock.patch(PATCH_POST, return_value=gms_response(good_content())) as post:
            response = self.upload(plan, image_bytes())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            'purchased_at': '2026-12-14', 'total_krw': 98150, 'store_name': '테스트상회',
            'items': [{'name': '감자', 'amount_krw': 35000}, {'name': '양파', 'amount_krw': 49000}],
        })
        plan.refresh_from_db()
        self.assertEqual((plan.status, plan.actual_total_krw, plan.purchased_at), ('planned', None, None))

        args, kwargs = post.call_args
        self.assertEqual(args[0], 'https://gms.example/v1/chat/completions')
        self.assertEqual(kwargs['headers'], {'Authorization': 'Bearer test-key'})
        self.assertEqual(kwargs['json']['model'], 'test-model')
        image_part = kwargs['json']['messages'][0]['content'][1]['image_url']['url']
        self.assertTrue(image_part.startswith('data:image/jpeg;base64,'))

    def test_jpeg_upload_is_accepted(self):
        plan = self.make_plan()
        with mock.patch(PATCH_POST, return_value=gms_response(good_content())):
            response = self.upload(plan, image_bytes('JPEG'), name='r.jpg', content_type='image/jpeg')
        self.assertEqual(response.status_code, 200)

    def test_other_users_plan_is_404_and_ai_is_not_called(self):
        plan = self.make_plan(user=self.other)
        with mock.patch(PATCH_POST) as post:
            self.assertEqual(self.upload(plan, image_bytes()).status_code, 404)
        post.assert_not_called()

    def test_completed_plan_is_rejected(self):
        plan = self.make_plan(status='completed', purchased_at='2026-12-15', actual_total_krw=1000)
        with mock.patch(PATCH_POST) as post:
            self.assertEqual(self.upload(plan, image_bytes()).status_code, 400)
        post.assert_not_called()

    def test_missing_image_returns_400(self):
        plan = self.make_plan()
        self.assertEqual(self.upload(plan).status_code, 400)
        self.assertIn('image', self.upload(plan, image_bytes(), field='file').json())

    def test_oversized_image_returns_413(self):
        plan = self.make_plan()
        with mock.patch(PATCH_POST) as post:
            response = self.upload(plan, b'0' * (receipt.MAX_IMAGE_BYTES + 1))
        self.assertEqual(response.status_code, 413)
        post.assert_not_called()

    def test_unsupported_or_fake_images_return_415(self):
        plan = self.make_plan()
        cases = (
            ('text', b'hello', 'r.png', 'image/png'),
            ('gif renamed to png', image_bytes('GIF'), 'r.png', 'image/png'),
            ('webp', image_bytes('WEBP'), 'r.jpg', 'image/jpeg'),
            ('truncated png', image_bytes()[:40], 'r.png', 'image/png'),
        )
        for label, data, name, content_type in cases:
            with self.subTest(label), mock.patch(PATCH_POST) as post:
                response = self.upload(plan, data, name=name, content_type=content_type)
                self.assertEqual(response.status_code, 415)
                post.assert_not_called()

    def test_ai_failures_return_502(self):
        plan = self.make_plan()
        failures = (
            {'side_effect': requests.Timeout()},
            {'side_effect': requests.ConnectionError()},
            {'return_value': gms_response('', status_code=500)},
            {'return_value': gms_response('', status_code=401)},
        )
        for failure in failures:
            with self.subTest(failure=str(failure)), mock.patch(PATCH_POST, **failure):
                self.assertEqual(self.upload(plan, image_bytes()).status_code, 502)

    def test_malformed_api_envelope_returns_502(self):
        plan = self.make_plan()
        broken = mock.Mock(status_code=200)
        broken.json.return_value = {'unexpected': True}
        with mock.patch(PATCH_POST, return_value=broken):
            self.assertEqual(self.upload(plan, image_bytes()).status_code, 502)

    def test_unreadable_answers_return_422(self):
        plan = self.make_plan()
        answers = (
            'not json', '[]', '{}', json.dumps({'total_krw': None}), good_content(total_krw=0),
            good_content(total_krw='abc'), good_content(total_krw=-5), good_content(total_krw=True),
        )
        for answer in answers:
            with self.subTest(answer=answer), mock.patch(PATCH_POST, return_value=gms_response(answer)):
                self.assertEqual(self.upload(plan, image_bytes()).status_code, 422)

    def test_error_messages_do_not_expose_the_key(self):
        plan = self.make_plan()
        with mock.patch(PATCH_POST, side_effect=requests.ConnectionError('Bearer test-key leaked')):
            response = self.upload(plan, image_bytes())
        self.assertNotIn('test-key', response.content.decode())


class ReceiptParsingTests(PurchasePlanTestCase):
    def parse(self, **overrides):
        return receipt.parse_result(good_content(**overrides))

    def test_amounts_accept_commas_floats_and_won_suffix(self):
        self.assertEqual(self.parse(total_krw='98,150원')['total_krw'], 98150)
        self.assertEqual(self.parse(total_krw=98150.0)['total_krw'], 98150)
        self.assertEqual(self.parse(total_krw=' 1,200 ')['total_krw'], 1200)

    def test_future_or_invalid_dates_become_null(self):
        tomorrow = (timezone.localdate() + timedelta(days=1)).isoformat()
        for value in (tomorrow, '2026-13-40', '14/12/2026', None, 20261214):
            with self.subTest(value=value):
                self.assertIsNone(self.parse(purchased_at=value)['purchased_at'])

    def test_bad_items_are_dropped_but_valid_ones_kept(self):
        items = [
            {'name': '감자', 'amount_krw': '35,000'}, {'name': '', 'amount_krw': 1},
            {'name': '양파', 'amount_krw': 'x'}, 'text', {'name': '대파', 'amount_krw': 14150},
        ]
        self.assertEqual(self.parse(items=items)['items'], [
            {'name': '감자', 'amount_krw': 35000}, {'name': '대파', 'amount_krw': 14150},
        ])

    def test_missing_optional_fields_are_null_or_empty(self):
        result = receipt.parse_result(json.dumps({'total_krw': 5000}))
        self.assertEqual(result, {'purchased_at': None, 'total_krw': 5000, 'store_name': None, 'items': []})

    def test_prompt_gets_todays_date_so_the_model_can_check_the_year(self):
        prompt = receipt.build_prompt(today=date(2026, 12, 21))
        self.assertIn('오늘은 2026-12-21입니다', prompt)
        self.assertNotIn('{today}', prompt)
        self.assertIn('"total_krw"', prompt)  # JSON 예시의 중괄호는 그대로 남는다

    def test_text_fields_are_trimmed_and_limited(self):
        result = self.parse(store_name='  ' + '가' * 300 + '  ')
        self.assertEqual(len(result['store_name']), 100)

    def test_item_count_is_limited(self):
        items = [{'name': f'품목{i}', 'amount_krw': i} for i in range(200)]
        self.assertEqual(len(self.parse(items=items)['items']), receipt.MAX_ITEMS)

    def test_large_images_are_downscaled_before_upload(self):
        data = image_bytes('PNG', size=(4000, 3000))
        uploaded = SimpleUploadedFile('big.png', data, content_type='image/png')
        sent = Image.open(io.BytesIO(receipt.prepare_image(uploaded)))
        self.assertEqual(sent.format, 'JPEG')
        self.assertLessEqual(max(sent.size), receipt.MAX_IMAGE_SIDE)
