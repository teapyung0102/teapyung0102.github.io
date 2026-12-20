# 고객 후기 칸 만들기 (2026-12-20 준비, 아직 홈페이지에 안 켬)
#
# .claude/ 폴더는 GitHub Pages가 내보내지 않음 → 여기 있는 건 홈페이지에 안 보임.
#
# 쓰는 법
#   python3 .claude/reviews/make-reviews.py
#       reviews.json 을 읽어 index.html 의 시공사례 칸 바로 아래에 '고객 후기' 칸을 넣는다(이미 있으면 새로 고침).
#       후기가 0개면 칸을 통째로 뺀다 → 홈페이지는 지금과 똑같아짐.
#   python3 .claude/reviews/make-reviews.py --data 예시.json --snippet 결과.html
#       index.html 은 건드리지 않고 칸 조각(style+section+script)만 파일로 뽑는다 (미리보기용).
#
# reviews.json 한 칸 (위에 있을수록 최신, 화면에도 그 순서대로 나옴)
#   {
#     "name":  "김○○",                 표시 이름 (뒤에 ' 님'은 자동으로 붙음. 손님이 원하는 닉네임도 됨)
#     "where": "안양",                 지역
#     "booth": "슈퍼싱글부스 · 1.5평",  부스 종류·크기 (사장님이 알고 있으니 채워 넣기)
#     "date":  "2026-12",              시공한 달
#     "text":  "후기 글",               손님 글 그대로 (맞춤법만 손봄). 줄바꿈은 \n
#     "photos": ["photos/review/2026-12-kim/1.jpg", ...]   1~5장. 첫 장이 카드 대표 사진
#   }
# 사진은 photos/review/날짜-이름/ 에 넣고 python3 .github/scripts/shrink_photos.py 로 줄일 것
# (카드에는 photos-s/review/... 작은 사본을, 크게 보기에는 원본을 씀).
import argparse, html, json, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
HERE = os.path.dirname(os.path.abspath(__file__))
START = '<!-- reviews:start'
END = '<!-- reviews:end -->'

CSS = r'''
/* 고객 후기: 1개면 크게 한 장, 2~3개면 나란히, 4개부터는 3개만 보이고 '모두 보기' (폰은 옆으로 넘김) */
.rv-list{display:flex;flex-wrap:wrap;justify-content:center;gap:20px}
.rv{display:flex;flex-direction:column;min-width:0;background:var(--card);border:1px solid var(--line);border-radius:16px;overflow:hidden;
  flex:0 0 calc((100% - 40px)/3)}
.rv-list.n2{max-width:880px;margin-inline:auto}
.rv-list.n2 .rv{flex-basis:calc((100% - 20px)/2)}
.rv-ph{position:relative;display:block;width:100%;aspect-ratio:4/3;padding:0;border:0;background:var(--ph);cursor:zoom-in;overflow:hidden}
.rv-ph img{width:100%;height:100%;object-fit:cover;display:block;transition:transform .4s}
.rv-ph:hover img{transform:scale(1.03)}
.rv-ph:focus-visible{outline:3px solid var(--dawn);outline-offset:-3px}
.rv-cnt{position:absolute;right:10px;bottom:10px;display:inline-flex;align-items:center;gap:5px;padding:4px 10px;border-radius:999px;
  background:rgba(23,26,40,.78);color:#fff;font-size:13px;font-weight:600;line-height:1.4}
.rv-cnt svg{width:14px;height:14px;fill:none;stroke:currentColor;stroke-width:2}
.rv-body{display:flex;flex-direction:column;gap:12px;flex:1;padding:18px 20px 20px;text-align:left}
.rv-tag{align-self:flex-start;padding:3px 10px;border-radius:999px;background:var(--ground-2);color:var(--ink-2);font-size:13px;font-weight:600}
.rv-text{position:relative;font-size:16px;line-height:1.75;color:var(--ink);display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:5;overflow:hidden}
.rv.open .rv-text{display:block;-webkit-line-clamp:unset}
.rv-more{align-self:flex-start;margin:-6px 0 0;padding:8px 0;border:0;background:none;font:inherit;font-size:14px;font-weight:600;color:var(--dawn-ink);cursor:pointer}
.rv-who{margin-top:auto;padding-top:12px;border-top:1px solid var(--line);font-size:14px;color:var(--ink-3)}
.rv-who b{color:var(--ink);font-size:15px;margin-right:6px}
.rv-all{display:none;width:max-content;align-items:center;margin:28px auto 0;min-height:52px;padding:0 28px;border:1.5px solid var(--ink);border-radius:10px;background:transparent;
  font:inherit;font-size:15px;font-weight:700;color:var(--ink);cursor:pointer}
.rv-dots{display:none}
.rv-write{margin-top:24px;text-align:center;font-size:15px;color:var(--ink-2)}
.rv-write a{display:inline-block;padding-block:10px;margin-block:-10px;color:var(--dawn-ink);font-weight:700}

/* 후기 1개: 크게 한 장 (사진이 여러 장이면 큰 사진 1 + 작은 사진 2) */
.rv-list.n1 .rv{flex-basis:100%;max-width:1000px}
.rv-list.n1 .rv-text{font-size:17px;-webkit-line-clamp:8}
.rv-grid{display:grid;gap:3px;aspect-ratio:4/3;background:var(--card)}
.rv-grid.g2{grid-template-columns:1fr 1fr}
.rv-grid.g3{grid-template-columns:2fr 1fr;grid-template-rows:1fr 1fr}
.rv-grid.g3 .rv-ph:first-child{grid-row:1/3}
.rv-grid .rv-ph{aspect-ratio:auto;height:100%}

@media (min-width:720px){
  .rv-list.n1 .rv{flex-direction:row}
  .rv-list.n1 .rv-ph,.rv-list.n1 .rv-grid{flex:0 0 56%}
  .rv-list.n1 .rv-body{justify-content:center;padding:32px 36px}
  .rv-list.n1 .rv-text{font-size:18px}
  .rv-list.nmany:not(.all) .rv:nth-child(n+4){display:none}
  .rv-list.nmany:not(.all)~.rv-all{display:flex}
}
@media (max-width:719px){
  /* 폰: 2개부터 한 줄로 두고 옆으로 넘겨 봄 (시공사례와 같은 방식) */
  .rv-list:not(.n1){flex-wrap:nowrap;justify-content:flex-start;gap:12px;overflow-x:auto;scroll-snap-type:x mandatory;
    margin-inline:calc(-1*var(--gutter));padding:0 var(--gutter) 4px;scroll-padding-inline:var(--gutter);scrollbar-width:none}
  .rv-list:not(.n1)::-webkit-scrollbar{display:none}
  .rv-list:not(.n1) .rv{flex:0 0 85%;scroll-snap-align:start}
  .rv-dots{display:flex;justify-content:center;gap:6px;margin-top:16px}
  .rv-dots i{width:7px;height:7px;border-radius:50%;background:var(--line);transition:background .2s,width .2s}
  .rv-dots i.on{width:18px;border-radius:4px;background:var(--dawn-ink)}
}

/* 사진 크게 보기 */
.rv-box{width:100vw;height:100vh;height:100dvh;max-width:none;max-height:none;margin:0;padding:0;border:0;background:rgba(12,14,22,.97);color:#fff}
.rv-box::backdrop{background:rgba(12,14,22,.97)}
.rv-track{display:flex;height:100%;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none;outline:0}
.rv-track::-webkit-scrollbar{display:none}
.rv-track figure{flex:0 0 100%;margin:0;display:flex;align-items:center;justify-content:center;padding:56px 12px 72px;scroll-snap-align:center}
.rv-track img{max-width:100%;max-height:100%;object-fit:contain}
.rv-x,.rv-prev,.rv-next{position:absolute;display:flex;align-items:center;justify-content:center;width:48px;height:48px;border:0;border-radius:50%;
  background:rgba(255,255,255,.12);color:#fff;font-size:28px;line-height:1;cursor:pointer}
.rv-x{top:calc(8px + env(safe-area-inset-top,0px));right:8px}
.rv-prev,.rv-next{top:50%;margin-top:-24px}
.rv-prev{left:12px}.rv-next{right:12px}
.rv-prev[disabled],.rv-next[disabled]{opacity:.25;cursor:default}
.rv-cap{position:absolute;left:0;right:0;bottom:calc(16px + env(safe-area-inset-bottom,0px));text-align:center;font-size:14px;color:#C9C4BA}
.rv-cap b{color:#fff;margin-right:8px}
.rv-box [hidden]{display:none}
@media (max-width:719px){.rv-prev,.rv-next{display:none}}
'''

JS = r'''
(function(){
  var sec=document.getElementById('reviews'); if(!sec) return;
  // 글이 길어 잘린 카드만 '더 보기'
  [].forEach.call(sec.querySelectorAll('.rv'),function(c){
    var t=c.querySelector('.rv-text'), b=c.querySelector('.rv-more'); if(!t||!b) return;
    function check(){ if(!c.classList.contains('open')) b.hidden = t.scrollHeight <= t.clientHeight+2; }
    check(); addEventListener('resize',check); if(document.fonts) document.fonts.ready.then(check);
    b.addEventListener('click',function(){ var o=c.classList.toggle('open'); b.textContent=o?'접기':'더 보기'; b.setAttribute('aria-expanded',o); });
  });
  // 폰: 옆으로 넘길 때 아래 점 표시
  var list=sec.querySelector('.rv-list'), dots=sec.querySelectorAll('.rv-dots i');
  if(dots.length) list.addEventListener('scroll',function(){
    var cards=list.children, k=0, x=list.scrollLeft+list.clientWidth/3;
    for(var i=0;i<cards.length;i++) if(cards[i].offsetLeft-list.offsetLeft<=x) k=i;
    if(list.scrollLeft+list.clientWidth>=list.scrollWidth-4) k=cards.length-1;
    [].forEach.call(dots,function(d,i){ d.classList.toggle('on',i===k); });
  },{passive:true});
  var all=sec.querySelector('.rv-all');
  if(all) all.addEventListener('click',function(){ sec.querySelector('.rv-list').classList.add('all'); all.remove(); });

  // 사진 크게 보기: 옆으로 넘기기(폰) · 화살표·키보드(PC)
  var box=sec.querySelector('.rv-box'); if(!box || !box.showModal) return;
  var track=box.querySelector('.rv-track'), cap=box.querySelector('.rv-cap'),
      prev=box.querySelector('.rv-prev'), next=box.querySelector('.rv-next'), n=0, who='';
  function at(){ return Math.round(track.scrollLeft/Math.max(1,track.clientWidth)); }
  function show(){ var i=at(); cap.innerHTML='<b>'+(i+1)+' / '+n+'</b>'+who; prev.disabled=i<=0; next.disabled=i>=n-1; prev.hidden=next.hidden=n<2; }
  function go(i){ track.scrollTo({left:i*track.clientWidth,behavior:'smooth'}); }
  [].forEach.call(sec.querySelectorAll('.rv-ph'),function(btn){
    btn.addEventListener('click',function(){
      var card=btn.closest('.rv'), list=JSON.parse(card.getAttribute('data-full')), k=+btn.getAttribute('data-i')||0;
      n=list.length; who=card.getAttribute('data-who');
      track.innerHTML=list.map(function(s){ return '<figure><img src="'+s+'" alt=""></figure>'; }).join('');
      box.showModal(); document.documentElement.style.overflow='hidden';
      track.scrollLeft=k*track.clientWidth; show(); track.focus();
    });
  });
  track.addEventListener('scroll',function(){ clearTimeout(track._t); track._t=setTimeout(show,60); });
  prev.addEventListener('click',function(){ go(at()-1); });
  next.addEventListener('click',function(){ go(at()+1); });
  box.querySelector('.rv-x').addEventListener('click',function(){ box.close(); });
  box.addEventListener('click',function(e){ if(e.target===box||e.target.tagName==='FIGURE') box.close(); });
  box.addEventListener('keydown',function(e){ if(e.key==='ArrowLeft') go(at()-1); if(e.key==='ArrowRight') go(at()+1); });
  box.addEventListener('close',function(){ document.documentElement.style.overflow=''; track.innerHTML=''; });
})();
'''

CAM = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/></svg>'


def esc(s):
    return html.escape(str(s or ''), quote=True)


def small(p, root):
    """카드용 작은 사본(photos-s/...)이 있으면 그걸, 없으면 원본"""
    if p.startswith('photos/'):
        sm = 'photos-s/' + p[len('photos/'):]
        if os.path.exists(os.path.join(root, sm)):
            return sm
    return p


def month(d):
    m = re.match(r'(\d{4})-(\d{1,2})', d or '')
    return f'{m.group(1)}년 {int(m.group(2))}월' if m else esc(d)


def card(r, featured, root):
    name = esc(r.get('name', '')).strip()
    who_txt = f'{name} 님' if name and not name.endswith('님') else name
    meta = ' · '.join(x for x in [esc(r.get('where')), month(r.get('date'))] if x)
    photos = list(r.get('photos') or [])
    alt = esc(' '.join(x for x in [r.get('where'), r.get('booth'), '방음부스 후기 사진'] if x))
    full = json.dumps(photos, ensure_ascii=False)
    who_cap = esc(' · '.join(x for x in [who_txt, r.get('where'), r.get('booth')] if x))

    def ph(i, extra=''):
        cnt = f'<span class="rv-cnt">{CAM}{len(photos)}</span>' if extra else ''
        return (f'<button type="button" class="rv-ph" data-i="{i}" aria-label="{esc(who_txt)} 사진 {len(photos)}장 중 {i+1}번째 크게 보기">'
                f'<img src="{esc(small(photos[i], root))}" alt="{alt}" loading="lazy">{cnt}</button>')

    if not photos:
        pic = ''
    elif featured and len(photos) >= 2:
        k = min(3, len(photos))
        tiles = [ph(i, 'cnt' if (i == k - 1 and len(photos) > k) else '') for i in range(k)]
        pic = f'<div class="rv-grid g{k}">' + ''.join(tiles) + '</div>'
    else:
        pic = ph(0, 'cnt' if len(photos) > 1 else '')

    text = '<br>'.join(esc(line) for line in str(r.get('text', '')).strip().split('\n'))
    tag = f'<span class="rv-tag">{esc(r.get("booth"))}</span>' if r.get('booth') else ''
    return (f'<article class="rv" data-full="{esc(full)}" data-who="{who_cap}">{pic}'
            f'<div class="rv-body">{tag}<p class="rv-text">{text}</p>'
            f'<button type="button" class="rv-more" aria-expanded="false" hidden>더 보기</button>'
            f'<p class="rv-who"><b>{who_txt}</b>{meta}</p></div></article>')


def render(reviews, root=ROOT, write_link=None):
    n = len(reviews)
    cls = 'n1' if n == 1 else 'n2' if n == 2 else 'n3' if n == 3 else 'nmany'
    cards = '\n        '.join(card(r, n == 1, root) for r in reviews)
    if write_link is None:
        write_link = os.path.exists(os.path.join(root, 'review', 'index.html'))
    more = f'\n      <button type="button" class="rv-all">후기 {n}개 모두 보기</button>' if n >= 4 else ''
    if n >= 2:
        more = '\n      <div class="rv-dots" aria-hidden="true">' + ''.join('<i class="on"></i>' if i == 0 else '<i></i>' for i in range(n)) + '</div>' + more
    link = ('\n      <p class="rv-write">새벽방음 부스를 쓰고 계신가요? <a href="review/">후기 남기기 →</a></p>'
            if write_link else '')
    return f'''{START}  고객 후기. 직접 고치지 말고 .claude/reviews/reviews.json 을 고친 뒤 python3 .claude/reviews/make-reviews.py -->
  <style>{CSS}</style>
  <section id="reviews" class="tint" aria-labelledby="reviews-t">
    <div class="wrap">
      <div class="head">
        <div class="eyebrow">고객 후기</div>
        <h2 id="reviews-t">직접 써 보신 분들의 이야기</h2>
        <p>새벽방음 부스를 쓰고 계신 분들이 보내 주신 사진과 후기예요.</p>
      </div>
      <div class="rv-list {cls}">
        {cards}
      </div>{more}{link}
    </div>
    <dialog class="rv-box" aria-label="후기 사진 크게 보기">
      <div class="rv-track" tabindex="-1"></div>
      <button type="button" class="rv-x" aria-label="닫기">&times;</button>
      <button type="button" class="rv-prev" aria-label="이전 사진">&#8249;</button>
      <button type="button" class="rv-next" aria-label="다음 사진">&#8250;</button>
      <p class="rv-cap" aria-live="polite"></p>
    </dialog>
  </section>
  <script>{JS}</script>
  {END}'''


def apply(index_path, block):
    src = open(index_path, encoding='utf-8').read()
    # 넣을 때 '  칸\n\n' 을 붙였으니 뺄 때도 그만큼만 뺀다 (0개로 돌리면 원래 파일과 똑같아짐)
    src = re.sub(r'[ \t]*' + re.escape(START) + r'.*?' + re.escape(END) + r'\n\n', '', src, flags=re.S)
    if block:
        anchor = '  <!-- 부스 이전 배너'
        if anchor not in src:
            sys.exit('시공사례 칸 다음 자리(<!-- 부스 이전 배너)를 못 찾음 — index.html 구조가 바뀌었는지 확인')
        src = src.replace(anchor, '  ' + block + '\n\n' + anchor, 1)
    open(index_path, 'w', encoding='utf-8').write(src)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default=os.path.join(HERE, 'reviews.json'))
    ap.add_argument('--snippet', help='index.html 대신 칸 조각만 이 파일로 저장')
    ap.add_argument('--root', default=ROOT, help='사진 사본을 찾을 기준 폴더')
    ap.add_argument('--write-link', choices=['auto', 'yes', 'no'], default='auto')
    a = ap.parse_args()
    reviews = json.load(open(a.data, encoding='utf-8'))
    wl = None if a.write_link == 'auto' else a.write_link == 'yes'
    block = render(reviews, a.root, wl) if reviews else ''
    if a.snippet:
        open(a.snippet, 'w', encoding='utf-8').write(block)
        print('조각 저장:', a.snippet, f'(후기 {len(reviews)}개)')
    else:
        apply(os.path.join(ROOT, 'index.html'), block)
        print(f'index.html: 고객 후기 {len(reviews)}개' + (' → 칸 넣음' if reviews else ' → 칸 없음(지금 홈페이지 그대로)'))
