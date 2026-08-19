#!/usr/bin/env python3
"""Scan Douyin collection markdown files and generate a self-contained HTML gallery."""

import os
import re
import json
from pathlib import Path
from html import escape

VAULT = Path(__file__).parent
OUTPUT = VAULT / "index.html"


def parse_frontmatter(content):
    match = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
    if not match:
        return {}
    fm = {}
    for line in match.group(1).split('\n'):
        if ':' in line:
            key, _, value = line.partition(':')
            key = key.strip()
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
                value = value[1:-1]
            fm[key] = value
    return fm


def extract_video_id(url):
    m = re.search(r'/video/(\d+)', url)
    return m.group(1) if m else None


def collect_data():
    categories = {}
    for item in sorted(VAULT.iterdir()):
        if not item.is_dir() or item.name in ('images', '.obsidian'):
            continue
        items = []
        for md in sorted(item.glob('*.md')):
            if md.name.startswith('00_'):
                continue
            content = md.read_text(encoding='utf-8')
            fm = parse_frontmatter(content)
            if not fm or not fm.get('url'):
                continue
            vid = extract_video_id(fm['url'])
            items.append({
                'title': fm.get('title', md.stem),
                'url': fm['url'],
                'author': fm.get('author', ''),
                'created': fm.get('created', ''),
                'video_id': vid,
                'image': f'images/{vid}.jpg' if vid else '',
            })
        if items:
            categories[item.name] = items
    total = sum(len(v) for v in categories.values())
    return {'categories': categories, 'total': total}


HTML_TEMPLATE = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=5.0">
<title>抖音收藏</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;background:#f5f5f7;color:#1a1a1a}
.header{background:#111;color:#fff;padding:12px 16px;position:sticky;top:0;z-index:100;box-shadow:0 2px 8px rgba(0,0,0,.15)}
.header-inner{max-width:1400px;margin:0 auto;display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.header h1{font-size:18px;white-space:nowrap}
.search-box{flex:1;min-width:160px;max-width:360px}
.search-box input{width:100%;padding:7px 14px;border:none;border-radius:18px;font-size:14px;background:#2a2a2a;color:#fff}
.search-box input::placeholder{color:#777}
.search-box input:focus{outline:none;background:#333}
.stats{font-size:12px;color:#888;white-space:nowrap}
.container{max-width:1400px;margin:0 auto;display:flex;min-height:calc(100vh - 52px)}
.sidebar{width:180px;background:#fff;border-right:1px solid #e5e5e5;padding:12px 0;position:sticky;top:52px;height:calc(100vh - 52px);overflow-y:auto;flex-shrink:0}
.sidebar h2{font-size:11px;color:#aaa;text-transform:uppercase;padding:0 16px 6px;letter-spacing:1px}
.cat-item{display:flex;justify-content:space-between;align-items:center;padding:9px 16px;cursor:pointer;font-size:13px;transition:background .12s}
.cat-item:hover{background:#f5f5f7}
.cat-item.active{background:#e8f0fe;color:#1a73e8;font-weight:600}
.cat-item .count{font-size:11px;color:#999;background:#f0f0f0;border-radius:9px;padding:1px 7px}
.cat-item.active .count{background:#d0e3fd;color:#1a73e8}
.main{flex:1;padding:16px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:14px}
.card{background:#fff;border-radius:10px;overflow:hidden;cursor:pointer;transition:transform .15s,box-shadow .15s;box-shadow:0 1px 3px rgba(0,0,0,.08)}
.card:hover{transform:translateY(-2px);box-shadow:0 4px 12px rgba(0,0,0,.12)}
.card:active{transform:translateY(0)}
.card-img-wrap{position:relative}
.card-img{width:100%;aspect-ratio:3/4;object-fit:cover;background:#f0f0f0;display:block}
.card-ph{width:100%;aspect-ratio:3/4;background:linear-gradient(135deg,#667eea,#764ba2);display:flex;align-items:center;justify-content:center;font-size:36px}
.play-icon{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);width:44px;height:44px;background:rgba(0,0,0,.55);border-radius:50%;display:flex;align-items:center;justify-content:center;opacity:0;transition:opacity .2s}
.card:hover .play-icon{opacity:1}
.play-icon::after{content:"";border-style:solid;border-width:7px 0 7px 12px;border-color:transparent transparent transparent #fff;margin-left:3px}
.card-body{padding:8px 10px}
.card-title{font-size:12px;line-height:1.4;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;margin-bottom:4px}
.card-meta{font-size:10px;color:#999;display:flex;justify-content:space-between;align-items:center}
.card-author{color:#1a73e8;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:60%}
.card-date{color:#bbb;flex-shrink:0}
.menu-toggle{display:none}
.overlay{display:none}
@media(max-width:768px){
  .sidebar{position:fixed;left:-220px;top:52px;width:200px;height:calc(100vh - 52px);z-index:99;transition:left .25s;box-shadow:2px 0 8px rgba(0,0,0,.1)}
  .sidebar.open{left:0}
  .main{padding:10px}
  .grid{grid-template-columns:repeat(auto-fill,minmax(145px,1fr));gap:8px}
  .card-title{font-size:11px}
  .card-body{padding:6px 8px}
  .menu-toggle{display:flex;align-items:center;justify-content:center;width:32px;height:32px;background:#2a2a2a;border-radius:6px;cursor:pointer;font-size:16px}
  .overlay{display:none;position:fixed;top:52px;left:0;right:0;bottom:0;background:rgba(0,0,0,.3);z-index:98}
  .overlay.show{display:block}
  .header h1{font-size:15px}
  .search-box{max-width:none}
  .stats{display:none}
}
</style>
</head>
<body>
<div class="header">
  <div class="header-inner">
    <div class="menu-toggle" onclick="toggleSidebar()">☰</div>
    <h1>📺 抖音收藏</h1>
    <div class="search-box"><input type="text" id="search" placeholder="搜索标题或作者..." oninput="filterCards()"></div>
    <div class="stats" id="stats"></div>
  </div>
</div>
<div class="overlay" id="overlay" onclick="toggleSidebar()"></div>
<div class="container">
  <div class="sidebar" id="sidebar">
    <h2>分类</h2>
    <div id="cat-list"></div>
  </div>
  <div class="main">
    <div class="grid" id="grid"></div>
    <div id="empty" style="display:none;text-align:center;padding:50px 20px;color:#999">
      <div style="font-size:40px;margin-bottom:8px">🔍</div>没有找到匹配的内容
    </div>
  </div>
</div>
<script>
const DATA = __JSON__;
let curCat='all', query='';

function init(){
  const cl = document.getElementById('cat-list');
  let h = '<div class="cat-item active" data-cat="all"><span>全部</span><span class="count">'+DATA.total+'</span></div>';
  for(const cat in DATA.categories){
    h += '<div class="cat-item" data-cat="'+cat+'"><span>'+cat+'</span><span class="count">'+DATA.categories[cat].length+'</span></div>';
  }
  cl.innerHTML = h;
  cl.querySelectorAll('.cat-item').forEach(el => el.addEventListener('click', () => selectCat(el.dataset.cat)));
  render();
}

function getItems(){
  let items = curCat==='all' ? [].concat(...Object.values(DATA.categories)) : (DATA.categories[curCat]||[]);
  if(query){
    const q = query.toLowerCase();
    items = items.filter(i => (i.title&&i.title.toLowerCase().includes(q)) || (i.author&&i.author.toLowerCase().includes(q)));
  }
  return items;
}

function render(){
  const items = getItems();
  const grid = document.getElementById('grid');
  const empty = document.getElementById('empty');
  document.getElementById('stats').textContent = items.length + ' / ' + DATA.total + ' 条';
  if(!items.length){ grid.innerHTML=''; empty.style.display='block'; return; }
  empty.style.display='none';
  grid.innerHTML = items.map(item => {
    const img = item.image
      ? '<div class="card-img-wrap"><img class="card-img" src="'+item.image+'" loading="lazy" onerror="this.parentNode.className=\'card-ph\';this.parentNode.innerHTML=\'🎬\'"><div class="play-icon"></div></div>'
      : '<div class="card-ph">🎬</div>';
    const title = esc(item.title||'');
    const author = esc(item.author||'');
    const date = item.created||'';
    const vid = item.video_id ? '"'+item.video_id+'"' : 'null';
    const url = esc(item.url);
    return '<div class="card" data-url="'+url+'" data-vid="'+(item.video_id||'')+'">'+img+
      '<div class="card-body"><div class="card-title">'+title+'</div>'+
      '<div class="card-meta"><span class="card-author">'+author+'</span><span class="card-date">'+date+'</span></div></div></div>';
  }).join('');
  grid.querySelectorAll('.card').forEach(card => card.addEventListener('click', () => openDouyin(card.dataset.url, card.dataset.vid)));
}

function esc(s){const d=document.createElement('div');d.textContent=s;return d.innerHTML}

function selectCat(cat){
  curCat = cat;
  document.querySelectorAll('.cat-item').forEach(el => el.classList.toggle('active', el.dataset.cat===cat));
  render();
  if(window.innerWidth<=768) toggleSidebar();
}

function filterCards(){ query=document.getElementById('search').value.trim(); render(); }

function openDouyin(url, vid){
  if(vid){
    var scheme = 'snssdk1128://aweme/detail/' + vid;
    var t = Date.now();
    window.location.href = scheme;
    setTimeout(function(){ if(Date.now()-t < 2000) window.location.href = url; }, 1500);
  } else { window.location.href = url; }
}

function toggleSidebar(){
  document.getElementById('sidebar').classList.toggle('open');
  document.getElementById('overlay').classList.toggle('show');
}

init();
</script>
</body>
</html>
'''


def main():
    data = collect_data()
    json_str = json.dumps(data, ensure_ascii=False)
    html = HTML_TEMPLATE.replace('__JSON__', json_str)
    OUTPUT.write_text(html, encoding='utf-8')
    print(f"✅ Generated: {OUTPUT}")
    print(f"   Total: {data['total']} videos")
    for cat, items in data['categories'].items():
        print(f"   {cat}: {len(items)}")


if __name__ == '__main__':
    main()
