# photos/ 안의 큰 사진을 긴 변 1920px, JPEG 품질 82로 줄인다 (이미 작은 사진은 그대로 둔다)
import glob, os
from PIL import Image, ImageOps

MAX = 1920
LIMIT = 1500 * 1024  # 크기가 1920 이하인데도 1.5MB 넘으면 다시 저장 (이미 줄인 사진을 거듭 압축하지 않게)

for f in glob.glob('photos/**/*', recursive=True):
    ext = os.path.splitext(f)[1].lower()
    if ext not in ('.jpg', '.jpeg', '.png', '.webp'):
        continue
    im = Image.open(f)
    if max(im.size) <= MAX and os.path.getsize(f) <= LIMIT:
        continue
    im = ImageOps.exif_transpose(im)
    im.thumbnail((MAX, MAX), Image.LANCZOS)
    if ext == '.png':
        im.save(f, 'PNG', optimize=True)
    elif ext == '.webp':
        im.save(f, 'WEBP', quality=82)
    else:
        im.convert('RGB').save(f, 'JPEG', quality=82, optimize=True, progressive=True)
    print('줄임:', f, im.size, os.path.getsize(f) // 1024, 'KB')

# 시공사례 칸(photos/case*/)과 고객 후기 카드(photos/review/*/)는 화면에 작게 나와서, 긴 변 1200px로 줄인 사본을 photos-s/ 에 따로 둔다.
# 홈페이지는 사본이 있으면 사본을, 없으면 원본을 쓴다. 원본이 지워지면 사본도 지운다.
SMALL = 1200
for f in glob.glob('photos/case*/*') + glob.glob('photos/review/*/*'):
    ext = os.path.splitext(f)[1].lower()
    if ext not in ('.jpg', '.jpeg', '.png', '.webp'):
        continue
    out = os.path.join('photos-s', os.path.relpath(f, 'photos'))
    if os.path.exists(out) and os.path.getmtime(out) >= os.path.getmtime(f):
        continue
    im = ImageOps.exif_transpose(Image.open(f))
    im.thumbnail((SMALL, SMALL), Image.LANCZOS)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if ext == '.png':
        im.save(out, 'PNG', optimize=True)
    elif ext == '.webp':
        im.save(out, 'WEBP', quality=78)
    else:
        im.convert('RGB').save(out, 'JPEG', quality=78, optimize=True, progressive=True)
    print('작은 사본:', out, im.size, os.path.getsize(out) // 1024, 'KB')
for out in glob.glob('photos-s/**/*', recursive=True):
    if os.path.isfile(out) and not os.path.exists(os.path.join('photos', os.path.relpath(out, 'photos-s'))):
        os.remove(out)
        print('사본 지움:', out)
