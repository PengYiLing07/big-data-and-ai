# -*- coding: utf-8 -*-
"""生成 A 线《阴阳师》新闻价值分类器的离线单页 HTML 界面。
模型参数直接导出自 新闻价值分类器.py（同一真源），前端 JS 逐位复刻 tokenize/朴素贝叶斯/余弦相似度。
输出：阴阳师新闻价值分类器.html（纯前端、零依赖、离线可开）。
"""
import json
import re
from pathlib import Path
import 新闻价值分类器 as clf

HERE = Path(__file__).parent
OUT = HERE / "阴阳师新闻价值分类器.html"

rows = clf.load_rows()
model = clf.NBClassifier(rows)
m = clf.evaluate(rows, k=5, threshold=clf.DEFAULT_THRESHOLD)

payload = {
    "meta": {
        "n": len(rows),
        "n_yes": sum(1 for r in rows if r[clf.LABEL] == "有"),
        "n_no": sum(1 for r in rows if r[clf.LABEL] == "无"),
        "V": model.V,
        "total_yes": model.total["有"],
        "total_no": model.total["无"],
        "base": model.base,
        "threshold": clf.DEFAULT_THRESHOLD,
        "signals": sorted(clf.SIGNAL_WORDS),
        "signal_weight": clf.SIGNAL_WEIGHT,
        "eval": m,
        "src_dist": {k: v for k, v in sorted(
            __import__("collections").Counter(r["来源"] for r in rows).items(),
            key=lambda x: -x[1])},
    },
    "cy": dict(model.count["有"]),
    "cn": dict(model.count["无"]),
    "samples": [
        [r["稳定编号"], r["来源"], r["脱敏正文"], r[clf.LABEL], r["原文定位"], r["判断理由"]]
        for r in rows
    ],
}

HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>《阴阳师》评论新闻价值分类器 · 基于真实标注数据</title>
<style>
:root{
  --paper:#f6f3ec; --card:#ffffff; --ink:#232936; --ink2:#5b6472; --ink3:#8b93a0;
  --line:#e6e0d4; --line2:#d8d0c0;
  --indigo:#2c4a7c; --indigo-soft:#eaf0f8;
  --vermilion:#b23a2e; --vermilion-soft:#fbeeec;
  --gold:#a9842e; --gold-soft:#f8f1df;
  --jade:#2e7a68; --jade-soft:#e8f4f0;
  --shadow:0 2px 14px rgba(44,40,28,.06),0 1px 3px rgba(44,40,28,.04);
  --r:14px;
}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:"PingFang SC","Microsoft YaHei","Hiragino Sans GB",system-ui,sans-serif;
  background:var(--paper);color:var(--ink);line-height:1.6;
  background-image:radial-gradient(rgba(169,132,46,.045) 1px,transparent 1px);
  background-size:22px 22px;-webkit-font-smoothing:antialiased}
.wrap{max-width:1180px;margin:0 auto;padding:0 22px 72px}
header{position:relative;padding:44px 0 30px;border-bottom:1px solid var(--line);margin-bottom:28px}
header::after{content:"";position:absolute;left:0;bottom:-1px;width:120px;height:2px;background:var(--vermilion)}
.brand{display:flex;align-items:center;gap:14px;margin-bottom:14px}
.seal{width:44px;height:44px;border-radius:10px;background:var(--vermilion);color:#fff;
  display:grid;place-items:center;font-family:"Songti SC","STSong",serif;
  font-size:22px;font-weight:700;box-shadow:0 3px 10px rgba(178,58,46,.28);flex:none}
.eyebrow{font-size:12px;letter-spacing:.16em;color:var(--gold);font-weight:600}
h1{font-family:"Songti SC","STSong","Noto Serif SC",serif;font-size:30px;font-weight:700;letter-spacing:.03em;line-height:1.3}
.sub{color:var(--ink2);font-size:14px;margin-top:8px;max-width:780px}
.badges{display:flex;flex-wrap:wrap;gap:8px;margin-top:18px}
.badge{font-size:12px;padding:5px 12px;border-radius:999px;border:1px solid var(--line2);
  background:var(--card);color:var(--ink2);display:inline-flex;align-items:center;gap:6px}
.badge b{color:var(--ink);font-weight:700}
.badge.hot{background:var(--vermilion-soft);border-color:#f0d6d2;color:var(--vermilion)}
.badge.hot b{color:var(--vermilion)}
.tabs{display:flex;gap:6px;border-bottom:1px solid var(--line);margin-bottom:24px;overflow-x:auto}
.tab{padding:10px 18px;font-size:14px;font-weight:600;color:var(--ink2);cursor:pointer;
  border:none;background:none;border-bottom:2px solid transparent;white-space:nowrap;transition:color .15s,border-color .15s}
.tab:hover{color:var(--ink)}
.tab.active{color:var(--indigo);border-bottom-color:var(--indigo)}
.view{display:none}.view.active{display:block;animation:fade .25s ease}
@keyframes fade{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
.grid{display:grid;gap:20px}.g-main{grid-template-columns:1.15fr .85fr;align-items:start}
.card{background:var(--card);border:1px solid var(--line);border-radius:var(--r);box-shadow:var(--shadow);padding:24px}
.card h2{font-family:"Songti SC","STSong",serif;font-size:19px;font-weight:700;display:flex;align-items:center;gap:9px;margin-bottom:4px}
.card h2 .num{font-family:system-ui,sans-serif;font-size:11px;font-weight:700;color:var(--gold);
  background:var(--gold-soft);border:1px solid #efe3c4;border-radius:6px;padding:2px 7px}
.card .desc{font-size:12.5px;color:var(--ink3);margin-bottom:18px}
.sec-title{font-size:13px;font-weight:700;color:var(--ink2);margin:20px 0 10px;display:flex;align-items:center;gap:8px}
.sec-title::before{content:"";width:3px;height:14px;background:var(--vermilion);border-radius:2px}
label.field{display:block;font-size:12.5px;font-weight:600;color:var(--ink2);margin-bottom:7px}
textarea{width:100%;font:inherit;font-size:14px;color:var(--ink);background:#fcfbf8;
  border:1px solid var(--line2);border-radius:10px;padding:11px 13px;outline:none;
  transition:border-color .15s,box-shadow .15s;resize:vertical;min-height:110px}
textarea:focus{border-color:var(--indigo);box-shadow:0 0 0 3px rgba(44,74,124,.1)}
.chips{display:flex;flex-wrap:wrap;gap:7px;margin-top:10px}
.chip{font-size:12px;padding:5px 11px;border-radius:8px;border:1px dashed var(--line2);
  background:#fcfbf8;color:var(--ink2);cursor:pointer;transition:all .15s}
.chip:hover{border-color:var(--indigo);color:var(--indigo);background:var(--indigo-soft)}
.btn{margin-top:14px;width:100%;padding:12px;font:inherit;font-size:15px;font-weight:700;
  color:#fff;background:var(--indigo);border:none;border-radius:10px;cursor:pointer;
  box-shadow:0 3px 10px rgba(44,74,124,.22);transition:transform .1s,background .15s}
.btn:hover{background:#223c68}.btn:active{transform:translateY(1px)}
.result{border:1px solid var(--line);border-radius:12px;background:#fcfbf8;padding:22px;margin-top:18px;text-align:center}
.gauge-wrap{display:flex;align-items:center;justify-content:center;gap:24px;flex-wrap:wrap}
.gauge{position:relative;width:132px;height:132px}
.gauge svg{transform:rotate(-90deg)}
.gauge .pct{position:absolute;inset:0;display:grid;place-items:center;font-size:26px;font-weight:800;font-family:system-ui,sans-serif}
.verdict{font-family:"Songti SC","STSong",serif;font-size:28px;font-weight:700}
.verdict.yes{color:var(--vermilion)}.verdict.no{color:var(--jade)}
.v-sub{font-size:12.5px;color:var(--ink3);margin-top:4px}
.tagrow{display:flex;flex-wrap:wrap;gap:6px;justify-content:center;margin-top:14px}
.tag{font-size:11.5px;padding:3px 9px;border-radius:6px;background:var(--vermilion-soft);color:var(--vermilion);border:1px solid #f0d6d2}
.tag.ev{background:var(--gold-soft);color:var(--gold);border-color:#efe3c4}
.sims{margin-top:16px;text-align:left}
.sim{border:1px solid var(--line);border-radius:9px;padding:10px 12px;margin-top:8px;background:#fff}
.sim .head{display:flex;justify-content:space-between;font-size:11.5px;color:var(--ink3);gap:8px;flex-wrap:wrap}
.sim .head b{color:var(--indigo)}
.sim .txt{font-size:13px;color:var(--ink);margin-top:5px}
.sim a{font-size:11px;color:var(--jade);text-decoration:none;word-break:break-all}
.sim a:hover{text-decoration:underline}
.kpis{display:grid;grid-template-columns:repeat(2,1fr);gap:12px}
.kpi{border:1px solid var(--line);border-radius:10px;padding:14px;background:#fcfbf8}
.kpi .v{font-size:24px;font-weight:800;color:var(--indigo);font-family:system-ui,sans-serif}
.kpi .l{font-size:11.5px;color:var(--ink3);margin-top:2px}
.bars{display:flex;flex-direction:column;gap:9px}
.bar-row{display:grid;grid-template-columns:150px 1fr 44px;align-items:center;gap:10px;font-size:12.5px}
.bar-track{background:#efeae0;border-radius:6px;height:16px;overflow:hidden}
.bar-fill{height:100%;background:var(--indigo);border-radius:6px}
.bar-fill.yes{background:var(--vermilion)}
table{width:100%;border-collapse:collapse;font-size:12.5px}
th,td{border-bottom:1px solid var(--line);padding:8px 10px;text-align:left}
th{color:var(--ink3);font-weight:600;font-size:11.5px}
.note{font-size:12px;color:var(--ink2);background:var(--gold-soft);border:1px solid #efe3c4;
  border-radius:9px;padding:12px 14px;margin-top:14px}
.note.red{background:var(--vermilion-soft);border-color:#f0d6d2;color:#7d2b22}
ul.clean{list-style:none;padding:0}ul.clean li{padding:6px 0 6px 18px;position:relative;font-size:13px;color:var(--ink2)}
ul.clean li::before{content:"";position:absolute;left:0;top:14px;width:6px;height:6px;border-radius:50%;background:var(--vermilion)}
.std{border-left:3px solid var(--indigo);padding:8px 12px;margin-bottom:8px;background:#fcfbf8;border-radius:0 8px 8px 0;font-size:13px}
.std b{color:var(--indigo)}
.threshold{display:flex;align-items:center;gap:12px;font-size:13px;color:var(--ink2);margin-top:8px}
.threshold input[type=range]{flex:1;accent-color:var(--indigo)}
.threshold .tv{font-weight:700;color:var(--indigo);min-width:44px;text-align:right}
footer{margin-top:40px;padding-top:20px;border-top:1px solid var(--line);font-size:12px;color:var(--ink3)}
</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="brand"><div class="seal">评</div>
    <div><div class="eyebrow">大数据与人工智能 · 课程作业 · A 线</div>
    <h1>《阴阳师》评论新闻价值分类器</h1></div></div>
  <div class="sub">基于 348 条四平台真实玩家评论标注训练——输入一条评论，判断<strong>有无新闻跟进价值</strong>，给出概率、命中证据词，并回溯最相似的真实样本与原文定位。纯统计、可解释、可追溯，非大模型主观生成。</div>
  <div class="badges">
    <span class="badge">训练样本 <b>__N__</b> 条</span>
    <span class="badge hot">判「有」<b>__NYES__</b> · 判「无」<b>__NNO__</b></span>
    <span class="badge">四平台正文去重</span>
    <span class="badge">交叉验证准确率 <b>__ACC__</b> · AUC <b>__AUC__</b></span>
  </div>
</header>

<div class="tabs">
  <button class="tab active" data-v="v1">评论分诊</button>
  <button class="tab" data-v="v2">数据与验证</button>
  <button class="tab" data-v="v3">方法与合规</button>
</div>

<div class="view active" id="v1">
  <div class="grid g-main">
    <div class="card">
      <h2><span class="num">01</span>输入一条玩家评论</h2>
      <div class="desc">把《阴阳师》真实评论贴进来，分类器按五条标准对应的词面特征给「有无新闻跟进价值」的概率。</div>
      <label class="field">评论正文</label>
      <textarea id="txt" placeholder="例如：随意封号，去申诉一直都是模板拒，找人工也是难如登天"></textarea>
      <div class="chips" id="chips"></div>
      <div class="threshold">判定阈值 <input type="range" id="thr" min="0.10" max="0.90" step="0.05" value="__THR__"><span class="tv" id="thrv">__THR__</span></div>
      <button class="btn" id="go">判断有无新闻跟进价值</button>
      <div class="note red">红线：有跟进价值 ≠ 已证实事实。评论只是用户陈述，分类器判断的是「值不值得记者去核实」，不是「说的是不是真的」。</div>
    </div>
    <div class="card">
      <h2><span class="num">02</span>分诊结果</h2>
      <div class="desc">概率来自 348 条真实标注的统计拟合，逐条可追溯到证据词与相似真实样本。</div>
      <div id="out"><div class="result" style="color:var(--ink3)">输入评论并点击按钮，查看分诊结果</div></div>
    </div>
  </div>
</div>

<div class="view" id="v2">
  <div class="grid g-main">
    <div class="card">
      <h2><span class="num">03</span>真实泛化表现（分层 5 折交叉验证）</h2>
      <div class="desc">每折用其余 4/5 真实数据训练、预测留出 1/5，非训练集内记忆，如实报告。</div>
      <div class="kpis" id="kpis"></div>
      <div class="sec-title">混淆矩阵（以「有新闻跟进价值」为正类）</div>
      <table id="cm"></table>
      <div class="note">正类仅 53 条（15.2%），类别不均衡，精确率与召回率存在权衡；这是文本对人工标注的统计拟合上限，不夸大。若把「对照核验_模板.csv」等训练集内评论再喂给分类器，会得到接近 100% 的「记忆」一致率，那不是泛化成绩，勿混淆。</div>
    </div>
    <div class="card">
      <h2><span class="num">04</span>训练数据分布（四平台正文去重）</h2>
      <div class="desc">348 条全部来自合规公开平台，按归一化正文去重，348/348 唯一。</div>
      <div class="sec-title">平台分布</div>
      <div class="bars" id="srcbars"></div>
      <div class="sec-title">判「有」53 条主要议题</div>
      <ul class="clean">
        <li>封号 / 禁言 / 申诉与人工客服（如 C-0001、C-0380）</li>
        <li>抽卡概率公示、暗改、杀熟质疑（如 C-0424、HY-0063）</li>
        <li>充值消费、吞抽卡、账号回收与销号条款（如 HY-0022、HY-0092）</li>
        <li>渠道数据不互通、适配声明与实际不符（如 HY-0087、C-0267）</li>
        <li>十周年 / 联动等活动规则与福利争议（如 C-0394、HY-0040）</li>
      </ul>
    </div>
  </div>
</div>

<div class="view" id="v3">
  <div class="grid g-main">
    <div class="card">
      <h2><span class="num">05</span>算法原理</h2>
      <div class="desc">纯标准库实现，与 Python 版 新闻价值分类器.py 逐位一致。</div>
      <ul class="clean">
        <li>读 348 条四平台真实标注（有 53 / 无 295），先验 P(有)=15.2%。</li>
        <li>中文文本用「字符 1-gram + 2-gram」词袋，五条标准信号词（封号/申诉、概率/公示、充值/权益、故障/适配、活动/规则）按 3 倍加权。</li>
        <li>训练多项式朴素贝叶斯（拉普拉斯平滑），对新评论算 P(有|文本) 与 P(无|文本)。</li>
        <li>输出命中信号词、对数贡献最大的证据词，以及余弦相似度最高的 3 条真实训练样本（带编号、来源、原文定位）。</li>
      </ul>
      <div class="sec-title">五条判断标准（对应 标注规范.md）</div>
      <div class="std"><b>1 规模性</b>：是否指向大量玩家的共性问题，而非个体吐槽</div>
      <div class="std"><b>2 可核实性</b>：有无具体可查线索（时间/活动名/金额/公告/截图）</div>
      <div class="std"><b>3 权益与公共属性</b>：是否涉及消费者合法权益、虚假宣传、隐私</div>
      <div class="std"><b>4 争议与传播潜力</b>：是否可能引发群体关注、舆情发酵</div>
      <div class="std"><b>5 时新与显著性</b>：是否关联周年庆、联动、版本更新等节点</div>
    </div>
    <div class="card">
      <h2><span class="num">06</span>合规与边界</h2>
      <div class="desc">单人作业口径，诚实划清范围。</div>
      <ul class="clean">
        <li><b>数据来源</b>：App Store 中国区官方公开评论、TapTap 阴阳师评价页、好游快爆公开评价、B站视频评论区，均为合规公开抓取并脱敏，留稳定编号与原文定位。</li>
        <li><b>不得当作事实认定</b>：所有评论为用户陈述，判「有」仅表示值得核实，不作真相判断。</li>
        <li><b>与大模型分诊对照</b>：本分类器是老师要求的「机器学习分类方案」，与 分诊prompt.txt 的大模型路线并列对照，呼应「机器学习方案仅作对照」。</li>
        <li><b>单人完成</b>：本作业为个人完成，一致率等小组协作环节不适用；AI 辅助标注底稿需本人复核留痕。</li>
        <li><b>换数据重跑</b>：修改 348 条标注表后，重跑 build_news_ui.py 即按新数据刷新本界面与概率。</li>
      </ul>
      <div class="note">界面离线可开、零依赖；算法与 新闻价值分类器.py 同源。若需差异说明或误选/漏选代价分析，见 data/核验报告.txt。</div>
    </div>
  </div>
</div>

<footer>《阴阳师》评论新闻价值分类器 · 基于 348 条四平台真实标注 · 岗位背景：网易游戏新媒体剪辑实习生（广州）· 2026-12-24</footer>
</div>

<script>
const DATA = __PAYLOAD_JSON__;
const $ = id => document.getElementById(id);
const META = DATA.meta, CY = DATA.cy, CN = DATA.cn, SAMPLES = DATA.samples;
const SIGNAL_SET = new Set(META.signals);
const SW = META.signal_weight;

function normText(s){
  return (s||'').toLowerCase().replace(/[^A-Za-z0-9_\u4e00-\u9fff]+/g,'');
}
function tokenize(text){
  const s = normText(text), toks = [];
  for(let i=0;i<s.length;i++){
    toks.push(s[i]);
    if(i+1<s.length) toks.push(s.slice(i,i+2));
  }
  const low = (text||'').toLowerCase();
  for(const w of META.signals){
    if(low.includes(w)) for(let k=0;k<SW;k++) toks.push(w.toLowerCase());
  }
  return toks;
}
function logProb(text){
  const toks = tokenize(text);
  let ly = Math.log(META.base), ln = Math.log(1-META.base);
  const contrib = {};
  for(const t of toks){
    const p1 = ((CY[t]||0)+1)/(META.total_yes+META.V);
    const p0 = ((CN[t]||0)+1)/(META.total_no+META.V);
    const d = Math.log(p1/p0);
    ly += Math.log(p1); ln += Math.log(p0);
    contrib[t] = (contrib[t]||0)+d;
  }
  const mx = Math.max(ly,ln);
  const e1 = Math.exp(ly-mx), e0 = Math.exp(ln-mx);
  const py = e1/(e1+e0);
  const ev = Object.entries(contrib).filter(x=>x[1]>0).sort((a,b)=>b[1]-a[1]).map(x=>x[0]);
  return {py, ev};
}
function predict(text, thr){const {py,ev}=logProb(text);return {lab:py>=thr?'有':'无', py, ev};}
function similar(text, k){
  const q = new Map();
  for(const t of tokenize(text)) q.set(t,(q.get(t)||0)+1);
  let qn = 0; for(const v of q.values()) qn += v*v; qn = Math.sqrt(qn)||1;
  const scored = SAMPLES.map(r=>{
    const c = new Map();
    for(const t of tokenize(r[2])) c.set(t,(c.get(t)||0)+1);
    let inter=0; for(const [t,v] of q) inter += v*(c.get(t)||0);
    let cn = 0; for(const v of c.values()) cn += v*v; cn = Math.sqrt(cn)||1;
    return [inter/(qn*cn), r];
  });
  scored.sort((a,b)=>b[0]-a[0]);
  return scored.slice(0,k);
}
function esc(s){return String(s||'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));}

function render(){
  const txt = $('txt').value.trim(), thr = parseFloat($('thr').value);
  $('thrv').textContent = thr.toFixed(2);
  if(!txt){$('out').innerHTML='<div class="result" style="color:var(--ink3)">请先输入一条评论</div>';return;}
  const {lab,py,ev} = predict(txt, thr);
  const sig = ev.filter(w=>SIGNAL_SET.has(w));
  const top = ev.slice(0,12);
  const R=54,C=2*Math.PI*R,pct=Math.round(py*100),off=C*(1-py);
  const sims = similar(txt,3);
  let html = '<div class="result">';
  html += '<div class="gauge-wrap"><div class="gauge"><svg width="132" height="132">'
    +'<circle cx="66" cy="66" r="'+R+'" fill="none" stroke="#efeae0" stroke-width="11"/>'
    +'<circle cx="66" cy="66" r="'+R+'" fill="none" stroke="'+(lab==='有'?'#b23a2e':'#2e7a68')+'" stroke-width="11" stroke-linecap="round" stroke-dasharray="'+C+'" stroke-dashoffset="'+off+'"/>'
    +'</svg><div class="pct" style="color:'+(lab==='有'?'#b23a2e':'#2e7a68')+'">'+pct+'%</div></div>'
    +'<div><div class="verdict '+lab.toLowerCase()+'">有无跟进价值：'+lab+'</div>'
    +'<div class="v-sub">P(有新闻跟进价值) = '+(py*100).toFixed(1)+'%　阈值 '+thr.toFixed(2)+'</div></div></div>';
  html += '<div class="tagrow">';
  html += sig.length ? sig.map(w=>'<span class="tag">信号 '+esc(w)+'</span>').join('') : '<span class="tag ev">未命中五条标准信号词</span>';
  html += top.map(w=>'<span class="tag ev">'+esc(w)+'</span>').join('');
  html += '</div>';
  html += '<div class="sims"><div class="sec-title">相似真实样本（供人工核对）</div>';
  for(const [s,r] of sims){
    html += '<div class="sim"><div class="head"><span><b>'+esc(r[0])+'</b> · '+esc(r[1])+' · 标注='+esc(r[3])+'</span><span>相似度 '+s.toFixed(2)+'</span></div>'
      +'<div class="txt">'+esc(r[2].slice(0,110))+(r[2].length>110?'…':'')+'</div>'
      +'<a href="'+esc(r[4])+'" target="_blank" rel="noopener">原文定位：'+esc(r[4])+'</a></div>';
  }
  html += '</div></div>';
  $('out').innerHTML = html;
}

// 视图切换
document.querySelectorAll('.tab').forEach(t=>t.onclick=()=>{
  document.querySelectorAll('.tab').forEach(x=>x.classList.remove('active'));
  document.querySelectorAll('.view').forEach(x=>x.classList.remove('active'));
  t.classList.add('active'); $(t.dataset.v).classList.add('active');
});
// 示例 chips
const EXAMPLES = [
  '随意封号，去申诉一直都是模板拒，找人工也是难如登天',
  '网易新条款一年不登录会销号',
  '连VIVO和荣耀都不能互通',
  '阴阳师真好玩！我还要充钱！',
  '课代表来啦 10、铃彦姬 阴界是真的好用'
];
$('chips').innerHTML = EXAMPLES.map((e,i)=>'<span class="chip" data-i="'+i+'">'+esc(e.slice(0,22))+(e.length>22?'…':'')+'</span>').join('');
document.querySelectorAll('.chip').forEach(c=>c.onclick=()=>{$('txt').value=EXAMPLES[+c.dataset.i];render();});
$('go').onclick=render; $('thr').oninput=render; $('txt').oninput=()=>{if($('txt').value.trim())render();};

// 数据看板
const e = META.eval;
$('kpis').innerHTML = [
  ['准确率', (e.acc*100).toFixed(1)+'%'],['AUC', e.auc.toFixed(3)],
  ['精确率', (e.prec*100).toFixed(1)+'%'],['召回率', (e.rec*100).toFixed(1)+'%'],
  ['F1', (e.f1*100).toFixed(1)+'%'],['样本', META.n+' 条']
].map(([l,v])=>'<div class="kpi"><div class="v">'+v+'</div><div class="l">'+l+'</div></div>').join('');
$('cm').innerHTML = '<tr><th></th><th>对照判「有」</th><th>对照判「无」</th></tr>'
  +'<tr><th>分类器判「有」</th><td>TP = '+e.tp+'</td><td>FP(误选) = '+e.fp+'</td></tr>'
  +'<tr><th>分类器判「无」</th><td>FN(漏选) = '+e.fn+'</td><td>TN = '+e.tn+'</td></tr>';
const sd = Object.entries(META.src_dist), sdMax = Math.max(...sd.map(x=>x[1]))||1;
$('srcbars').innerHTML = sd.map(([n,v])=>'<div class="bar-row"><span>'+esc(n)+'</span><div class="bar-track"><div class="bar-fill" style="width:'+(v/sdMax*100)+'%"></div></div><b>'+v+'</b></div>').join('');
render();
</script>
</body>
</html>
"""

html = HTML.replace("__PAYLOAD_JSON__", json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
for k, v in {
    "__N__": str(payload["meta"]["n"]),
    "__NYES__": str(payload["meta"]["n_yes"]),
    "__NNO__": str(payload["meta"]["n_no"]),
    "__ACC__": f"{m['acc']:.1%}",
    "__AUC__": f"{m['auc']:.3f}",
    "__THR__": f"{clf.DEFAULT_THRESHOLD:.2f}",
}.items():
    html = html.replace(k, v)

OUT.write_text(html, encoding="utf-8")
print(f"生成 {OUT.name}：{len(html)} 字符，词表 {model.V}，样本 {len(rows)}")
