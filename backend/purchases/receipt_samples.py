"""영수증 인식 정확도 평가용 가짜 영수증을 만든다.

실제 영수증이 아니라 PIL로 그린 합성 이미지다. 레이아웃·날짜 형식·방해 숫자(사업자번호, 받은 돈 등)·
촬영 상태(구김, 어두움, 흐림 등)를 섞어 정답(ground truth)과 함께 만든다. 같은 seed는 같은 결과를 만든다.
"""
import math
import os
import random
from dataclasses import dataclass, field

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

FONT_CANDIDATES = (
    os.environ.get('RECEIPT_FONT', ''),
    'C:/Windows/Fonts/malgun.ttf',
    '/usr/share/fonts/truetype/nanum/NanumGothic.ttf',
    '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
    '/System/Library/Fonts/AppleSDGothicNeo.ttc',
)

STORES = (
    '가나다 식자재마트', '한울 농산', '푸른들 유통', '경동 청과', '서울 신선마켓',
    '대박 야채가게', '우리 식자재 센터', '초록마을 상회',
)
# (품목명, kg당 가격 범위)
PRODUCE = (
    ('감자(수미)', (2400, 3600)), ('양파', (2000, 3200)), ('대파', (3000, 5200)),
    ('당근', (1800, 3400)), ('시금치', (5000, 9000)), ('부추', (4500, 8000)),
    ('깐마늘', (8500, 12500)), ('토마토', (2900, 5600)), ('깻잎', (7000, 13000)),
    ('애호박', (2200, 4200)), ('새송이버섯', (3800, 6200)), ('청양고추', (6500, 11500)),
)
LAYOUTS = ('columns', 'two_line', 'thermal_vat', 'card_slip', 'cash_change')
DEGRADATIONS = (
    'clean', 'crumple', 'dark', 'blur', 'tilt_faded', 'worst',
    'lowres', 'shadow', 'glare', 'perspective', 'jpeg_low', 'blur_hard', 'lowres_hard',
)


@dataclass
class Sample:
    name: str
    layout: str
    degradation: str
    store: str
    date: str          # 정답 구매일 YYYY-MM-DD
    total: int         # 정답 결제 금액
    items: list = field(default_factory=list)   # [(품목명, 금액)]
    path: str = ''


def find_font():
    for path in FONT_CANDIDATES:
        if path and os.path.exists(path):
            return path
    raise RuntimeError('한글 글꼴을 찾지 못했습니다. RECEIPT_FONT 환경변수에 .ttf 경로를 지정하세요.')


def won(n):
    return f'{n:,}'


def date_text(rng, iso):
    y, m, d = iso.split('-')
    style = rng.choice(('dash', 'slash', 'dot', 'short', 'korean'))
    clock = f'{rng.randint(8, 18):02d}:{rng.randint(0, 59):02d}'
    return {
        'dash': f'{y}-{m}-{d} {clock}',
        'slash': f'{y}/{m}/{d} {clock}:{rng.randint(0, 59):02d}',
        'dot': f'{y}.{m}.{d}  {clock}',
        'short': f'{y[2:]}-{m}-{d} {clock}',
        'korean': f'{y}년 {int(m)}월 {int(d)}일 {clock}',
    }[style]


def make_content(rng, name, layout, degradation):
    """영수증에 적을 줄과 정답을 만든다."""
    store = rng.choice(STORES)
    # 서버가 미래 날짜를 걸러내므로 정답 날짜는 항상 오늘(2026-12-21) 이전으로 둔다.
    iso = f'2026-{rng.choice((10, 11, 12)):02d}-{rng.randint(1, 20):02d}'
    picked = rng.sample(PRODUCE, rng.randint(3, 6))
    items = []
    for label, (low, high) in picked:
        kg = round(rng.choice((0.5, 1, 1.5, 2, 2.5, 3, 4, 5, 8, 10, 20)), 1)
        unit = rng.randrange(low, high, 10)
        items.append((label, kg, unit, int(round(kg * unit / 10.0)) * 10))
    subtotal = sum(i[3] for i in items)
    discount = rng.choice((0, 0, 0, 500, 1000, 2000)) if layout != 'card_slip' else 0
    total = subtotal - discount
    biz = f'{rng.randint(100, 999)}-{rng.randint(10, 99)}-{rng.randint(10000, 99999)}'
    tel = f'02-{rng.randint(200, 999)}-{rng.randint(1000, 9999)}'
    when = date_text(rng, iso)
    rule = '-' * 30
    L = []   # (텍스트, 큰 글씨 여부)

    def add(text, big=False):
        L.append((text, big))

    add(store, True)
    add(f'사업자 {biz}')
    add(f'TEL {tel}')
    add(f'{when}')
    add(rule)
    if layout == 'columns':
        add('품목        수량    단가     금액')
        for label, kg, unit, amount in items:
            add(f'{label:<8}{kg:>5}kg {won(unit):>7} {won(amount):>8}')
    elif layout == 'two_line':
        for i, (label, kg, unit, amount) in enumerate(items, 1):
            add(f'{i:02d} {label}')
            add(f'      {kg}kg x {won(unit)}        {won(amount)}')
    elif layout == 'thermal_vat':
        for label, kg, unit, amount in items:
            add(f'{label}  {kg}kg  {won(amount)}')
    elif layout == 'card_slip':
        add('[신용카드 매출전표]')
        for label, kg, unit, amount in items:
            add(f'{label:<10}{kg}kg  {won(amount):>8}')
    else:
        for label, kg, unit, amount in items:
            add(f'{label:<10}{kg:>5}kg {won(amount):>8}')
    add(rule)
    if discount:
        add(f'소계                 {won(subtotal)}')
        add(f'할인                -{won(discount)}')
    if layout == 'thermal_vat':
        supply = int(round(total / 1.1))
        add(f'과세물품가액         {won(supply)}')
        add(f'부가세               {won(total - supply)}')
    add(f'합계금액        {won(total)}원', True)
    if layout == 'card_slip':
        add(f'카드번호 4521-****-****-{rng.randint(1000, 9999)}')
        add(f'승인번호 {rng.randint(10000000, 99999999)}')
        add(f'결제금액        {won(total)}원')
    elif layout == 'cash_change':
        given = ((total // 10000) + 1) * 10000
        add(f'받은금액        {won(given)}')
        add(f'거스름돈        {won(given - total)}')
    sample = Sample(
        name=name, layout=layout, degradation=degradation, store=store, date=iso, total=total,
        items=[(label, amount) for label, _, _, amount in items],
    )
    return sample, L


def draw(lines, rng):
    font_path = find_font()
    size = rng.choice((22, 24, 26))
    normal = ImageFont.truetype(font_path, size)
    big = ImageFont.truetype(font_path, size + 6)
    line_h = size + 14
    width = rng.choice((520, 560, 600))
    img = Image.new('RGB', (width, 70 + line_h * len(lines) + 30), rng.choice(((255, 255, 255), (250, 247, 238))))
    d = ImageDraw.Draw(img)
    y = 30
    for text, is_big in lines:
        d.text((28, y), text, fill=rng.choice(((0, 0, 0), (35, 35, 35))), font=big if is_big else normal)
        y += line_h + (4 if is_big else 0)
    return img


def table_background(img, angle, color=(92, 72, 56)):
    canvas = Image.new('RGB', (img.width + 320, img.height + 320), color)
    canvas.paste(img.rotate(angle, expand=True, fillcolor=color), (90, 90))
    return canvas


def crumple(img, rng):
    w, h = img.size
    src = img.load()
    out = Image.new('RGB', (w, h))
    dst = out.load()
    px, py = rng.uniform(18, 30), rng.uniform(22, 34)
    for y in range(h):
        for x in range(w):
            sx = int(x + 7 * math.sin(y / px) + 5 * math.sin((x + y) / 31.0))
            sy = int(y + 6 * math.sin(x / py))
            dst[x, y] = src[min(max(sx, 0), w - 1), min(max(sy, 0), h - 1)]
    shade = Image.new('L', (w, h), 255)
    sd = ImageDraw.Draw(shade)
    for _ in range(14):
        y0 = rng.randint(0, h)
        sd.line((0, y0, w, y0 + rng.randint(-40, 40)), fill=rng.randint(140, 200), width=rng.randint(3, 9))
    shade = shade.filter(ImageFilter.GaussianBlur(4))
    return ImageChops.multiply(out, Image.merge('RGB', (shade,) * 3)).filter(ImageFilter.GaussianBlur(0.8))


def degrade(img, kind, rng):
    w, h = img.size
    quality = 80
    if kind == 'crumple':
        img = crumple(img, rng)
        quality = 70
    elif kind == 'dark':
        dark = ImageEnhance.Brightness(img).enhance(0.38)
        img = Image.blend(dark, Image.effect_noise(img.size, 40).convert('RGB'), 0.18)
        quality = 60
    elif kind == 'blur':
        img = img.resize((w // 2, h // 2)).filter(ImageFilter.GaussianBlur(1.6)).resize((w, h))
        quality = 50
    elif kind == 'blur_hard':
        img = img.resize((int(w * 0.3), int(h * 0.3))).filter(ImageFilter.GaussianBlur(1.3)).resize((w, h))
        img = img.filter(ImageFilter.GaussianBlur(1.2))
        quality = 40
    elif kind == 'lowres_hard':
        img = img.resize((int(w * 0.26), int(h * 0.26))).resize((w, h))
        quality = 35
    elif kind == 'tilt_faded':
        faded = ImageEnhance.Brightness(ImageEnhance.Contrast(img).enhance(0.45)).enhance(1.15)
        img = table_background(faded, rng.choice((-14, 14)))
        quality = 75
    elif kind == 'worst':
        img = table_background(crumple(img, rng), rng.choice((-9, 9)))
        img = ImageEnhance.Brightness(img).enhance(0.6).filter(ImageFilter.GaussianBlur(1.2))
        quality = 45
    elif kind == 'lowres':
        img = img.resize((int(w * 0.42), int(h * 0.42))).resize((w, h))
        quality = 55
    elif kind == 'shadow':
        shade = Image.linear_gradient('L').resize((w, h)).rotate(rng.choice((0, 90, 180, 270)))
        shade = ImageEnhance.Brightness(shade).enhance(0.55).point(lambda v: 110 + v // 2)
        img = ImageChops.multiply(img, Image.merge('RGB', (shade,) * 3))
    elif kind == 'glare':
        glare = Image.new('L', (w, h), 0)
        cx, cy = rng.randint(w // 4, 3 * w // 4), rng.randint(h // 4, 3 * h // 4)
        ImageDraw.Draw(glare).ellipse((cx - 90, cy - 70, cx + 90, cy + 70), fill=235)
        glare = glare.filter(ImageFilter.GaussianBlur(35))
        img = Image.composite(Image.new('RGB', (w, h), (255, 255, 255)), img, glare)
    elif kind == 'perspective':
        k = rng.uniform(0.06, 0.12)
        coeffs = (1, k, 0, 0, 1, 0, k / w, 0)
        img = table_background(img.transform((w, h), Image.PERSPECTIVE, coeffs, Image.BICUBIC, fillcolor=(92, 72, 56)), 0)
        quality = 70
    elif kind == 'jpeg_low':
        quality = 18
    return img, quality


def generate(directory, count=14, seed=1, prefix='s'):
    """directory 아래에 count장을 만들고 Sample 목록을 돌려준다."""
    os.makedirs(directory, exist_ok=True)
    samples = []
    for i in range(count):
        rng = random.Random(f'{seed}-{i}')
        name = f'{prefix}{seed}_{i + 1:02d}'
        layout = LAYOUTS[i % len(LAYOUTS)]
        degradation = DEGRADATIONS[(i + seed) % len(DEGRADATIONS)]
        sample, lines = make_content(rng, name, layout, degradation)
        img, quality = degrade(draw(lines, rng), degradation, rng)
        sample.path = os.path.join(directory, f'{name}_{layout}_{degradation}.jpg')
        img.convert('RGB').save(sample.path, quality=quality)
        samples.append(sample)
    return samples
