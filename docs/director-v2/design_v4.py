from pathlib import Path
from math import sin,cos,pi
import subprocess,tempfile
base=Path(__file__).resolve().with_name("CS-AIGC-director-v4")
h=['''<!DOCTYPE html><meta charset=utf-8><title>有温度 AI ｜ 视频制作与客户交付系统规范</title>
<style>
@page{size:A4;margin:0}
*{box-sizing:border-box}body{margin:0;color:#161717;font:16px/1.65 "PingFang SC",sans-serif;-webkit-print-color-adjust:exact}
section{position:relative;width:210mm;height:296.9mm;background:#f6f4ed;padding:48px 56px;break-after:page;overflow:hidden}
section:last-child{break-after:auto}header,footer,.flex{display:flex;justify-content:space-between;align-items:center}
header,footer,label,.mono{font: bold 13px/1.4 "Helvetica Neue",Arial,sans-serif;letter-spacing:1.4px}
header{border-bottom:1.5px solid;padding-bottom:15px}footer{position:absolute;bottom:35px;left:56px;right:56px;border-top:1px solid;padding-top:13px}
i{display:inline-block;width:12px;height:12px;margin-right:9px;background:#ff512f;border-radius:50%}
h1,h2,h3,p{margin:0}h1{font:700 58px/1.18 "PingFang SC";letter-spacing:-2px;margin:10px 0 17px}
label{display:block;color:#c33516;margin-top:38px}h2{font-size:23px;margin:19px 0 8px}p{font-size:17px}
.row{display:grid;grid-template-columns:74px 145px auto;align-items:center;border-top:1px solid #afaea7;padding:15px 0;gap:8px}
.row b{font-size:19px}.num{font:600 32px Arial;color:#d33d1c}
.note{padding:15px 21px;background:#191b1c;color:white;margin-top:18px;font-size:16px}
.note b{color:#ff7855}.dark{background:#17191a;color:#f6f4ed}.dark label,.dark .num{color:#ff6744}
svg{display:block;width:100%}.dark .row{border-color:#535454}
.cover svg{position:absolute;width:772px;left:104px;top:319px}
.cover h1{font-size:74px;line-height:1.14;margin-top:22px;position:relative;z-index:2}
.cover footer{border:0}.cover label{margin-top:53px}
.shot{grid-template-columns:50px 98px 130px auto;padding:12px 0;min-height:76px}.shot b{font-size:17px}
.shot .num{font-size:24px}.shot .mono{font-size:14px}
.bar{height:41px;display:flex;margin:28px 0 16px}.bar div{background:#fc5734;color:#131415;padding:9px 10px;border-right:3px solid #f6f4ed;font:bold 17px Arial}.bar div:nth-child(even){background:#282a29;color:white}
</style>''']
def start(n,en,title,lead,dark=''):
 h.append(f'<section class="{dark}"><header><span><i></i>有温度 AI　 /　 CS AIGC</span><span>DIRECTOR’S MANUAL　　04</span></header><footer><span>视频制作与客户交付系统规范</span><span>2026.12.24　　 {n:02} / 06</span></footer><label>{en}</label><h1>{title}</h1><p>{lead}</p>')
def rows(data):
 for k,t,d in data:h.append(f'<div class="row"><span class="num">{k}</span><b>{t}</b><div>{d}</div></div>')
def sub(t,d):h.append(f'<h2>{t}</h2><p>{d}</p>')
def note(s):h.append('<div class="note">'+s+'</div>')
def end():h.append('</section>')
start(1,'PRODUCTION　 /　 CLIENT DELIVERY','视频制作与<br>客户交付系统规范','','dark cover')
h.append('<svg viewBox="-435 -435 870 870"><circle r="366" fill="#ff512e"/>')
for j in range(38):
 h.append(f'<circle r="{372+j*1.55}" fill="none" stroke="#ff512e" stroke-width=".65"/>')
for j in range(8):
 h.append(f'<path transform="rotate({45*j})" d="M-42 -102 L85 -340 Q222 -305 293 -182 L102 -42 L42 -102Z" stroke="#ff512e" stroke-width="5" fill="#17191a"/>')
for j in range(120):
 h.append(f'<path transform="rotate({j*3})" d="M0 -329v{16 if j%5==0 else 6}" stroke="#f6f4ed" stroke-width="1.3"/>')
h.append('<circle r="84" fill="#17191a"/><circle r="63" fill="none" stroke="#f6f4ed"/><circle r="15" fill="#ff512e"/><path d="M-40 0H40M0 -40V40" stroke="white"/></svg>')
end()
start(2,'01　 /　 APPROVALS','六次确认，留好每一版','客户确认哪一版，就存哪一版。每次记下确认对象、版本、日期、确认人和原话。')
h.append('<div style="height:36px"></div>')
rows([('A','需求与订单','明确用途、受众、片长、画幅、交期和最终确认人。按订单核对修改约定。'),('B','完整剧本','核实人物事实和出场顺序。按角色逐句核对原台词，过长先拆段。'),('C','美术设定','逐张确认定妆、服装、空景和关键道具。锁定本版母图，后续画面沿用。'),('D','静态分镜','先审多格构图，再审独立高清图及移动路线。逐条核对起止姿态与衔接。'),('P','动态预演','将已审图按时码剪成无声预演。核对节奏、出场、对白时长与切点，单独确认预演版本。'),('E','成片验收','逐条回看样片，再审带水印初剪。复核真实表演、声音、口型和剪辑，确认最终版本。')])
note('<b>正式制作前</b>　静态分镜通过后仍需确认动态预演。图像生成需获授权，收费视频制作须逐次另获授权。内部自检、客户签认和对外发送分别记录。')
end()
start(3,'02　 /　 SHOT INDEX','从成片找到那一格','客户说“第 25 秒，员工抬头太早”。从成片时码查到单条视频，再找到分镜图和源文件。','dark')
h.append('''<div style="margin:34px 0 26px;background:#ff5a36;color:#161717;padding:29px"><div class="mono">成片时间　　　　　　　　单条视频　　　　　　　分镜编号</div>
<div style="font:bold 42px/1.6 Arial;letter-spacing:-2px">00:25　→　V03　→　V03-04</div>成片 00:20 开始使用 V03，顺剪至片内第 5 秒，对应资产 SH18。</div>''')
rows([('01','拆到动作','每次切镜、动作转折、视线、表情、机位或人物进出变化都补图。连续运镜可有多格，格数不限。'),('02','逐格标注','交独立无字高清全彩图。图外写编号、双时码、动作起止、服装、表情、视线、台词、声音、景别、焦段及运镜。'),('03','关联素材','沿用原 N 或 V 编号，绑定 SH 图、场景、道具、提示词、参考图、样片路径与版本。新图逐张通过后再嵌入。'),('04','回看实片','核实动作落点、口型、台词、时长和前后接戏。保留计划时间与实际剪入点，变速或裁剪后更新成片时码。')])
sub('制作参数　/　MAGI-2','单条 4–30 秒整数时长，1080p、25 fps。最多选 10 张干净参考图，自然衔接。带字审稿图留作审阅，走位参考另存干净版本。')
end()
start(4,'03　 /　 BLOCKING','会议室里的两条路线','V03　 /　 15 秒　 /　 L3 转角纵深　 /　 俯视示意，图上方为窗。')
h.append('''<svg style="margin:16px 0 8px" viewBox="0 0 680 367">
<defs><pattern id="g" width="23" height="23" patternUnits="userSpaceOnUse"><path d="M23 0H0V23" stroke="#36393a" fill="none"/></pattern></defs>
<rect width="680" height="367" fill="#191b1c"/><rect width="680" height="367" fill="url(#g)"/>
<path d="M60 189V28H620V335H60V267M160 35H480" stroke="#e6e3db" stroke-width="3" fill="none"/>
<path d="M60 189H138A78 78 0 0 1 60 267" fill="none" stroke="white" stroke-dasharray="5 4"/>
<path d="M420 295L485 97L589 225Z" fill="#f2ca51" opacity=".21"/>
<rect x="174" y="105" width="316" height="80" rx="12" fill="#f6f4ed"/>
<g fill="#56ca97"><circle cx="226" cy="77" r="16"/><circle cx="333" cy="77" r="16"/><circle cx="437" cy="77" r="16"/></g>
<path d="M226 77L147 226M437 77L536 167" stroke="#56ca97" stroke-width="2" stroke-dasharray="6 5"/>
<path d="M39 230H520Q540 230 540 209V164" fill="none" stroke="#ff5836" stroke-width="5"/>
<path fill="#ff5836" d="M190 220L207 230L190 240ZM406 220L423 230L406 240ZM528 177L540 155L552 177Z"/>
<g fill="#ff5836"><circle cx="147" cy="230" r="8"/><circle cx="540" cy="155" r="8"/></g>
<path d="M152 295H420" stroke="#60adff" stroke-width="4"/><path fill="#60adff" d="M305 285L323 295L305 305ZM138 285H166V305H138ZM406 285H434V305H406Z"/>
<g fill="white" font-size="15" font-weight="bold"><text x="307" y="151" fill="#171819">会议桌</text><text x="12" y="215">入口</text><text x="117" y="260">推门</text><text x="489" y="258">转向</text><text x="518" y="131">停下</text><text x="117" y="324">机位 A</text><text x="392" y="324">机位 B</text><text x="493" y="80">员工</text></g></svg>
<div class="flex mono"><span style="color:#c23717">━ 老板</span><span style="color:#16744f">● 员工　┄ 视线</span><span style="color:#2461a0">━ 摄影机</span><span>扇区　取景范围</span></div>''')
sub('D01　00–07 秒　 /　 进门','老板推门向画右走两步。机位 A 避开门扇，切员工反应时，目光看向门口。')
sub('D02　07–15 秒　 /　 停在桌角','沿桌前通道走到右侧再转向。摄影机同侧跟拍至 B，后退再缓推。核对下一条的站位、手势和视线。')
note('<b>何时出图</b>　L1 微动按需。L2 平移、L3 转角纵深必出。L4 多人交叉至少分两张。多镜、超过 20 秒、追逐、环绕、一镜到底、跨条接戏及 S4 均出图。正式项目按时段分图，共用同一底图，检查越轴、穿桌与遮挡。')
end()
start(5,'04　 /　 SHOT LIST','15 秒，七个画面落点','V03　 /　 成片 00:20–00:35　 /　 色条宽度表示每格持续时间。')
h.append('<div class="bar">'+''.join(f'<div style="width:{d/15*100}%">0{i}</div>' for i,d in enumerate([2,1,2,2,3,3,2],1))+'</div>')
for i,(time,t,d) in enumerate([
('00–02','全景缓推','员工低头记笔记。画右留出门口，保留笔尖摩擦声。'),
('02–03','门把特写','把手压下，锁舌轻响。门缝亮起时切镜。'),
('03–05','低机位中景','老板推门向右走两步，收下巴，目光投向桌角。'),
('05–07','反应近景','笔尖先停，眼睛看向门口，再抬头。几位员工错开反应。'),
('07–10','侧向跟拍','老板沿桌前通道前行。摄影机保持在同侧，脚步声渐近。'),
('10–13','中近景','到桌角站定，右手整理衣襟后放下。摄影机从后退转为缓推。'),
('13–15','面部特写','老板微笑说“大家早。”目光留在员工方向，接 V04 的反应。')],1):
 h.append(f'<div class="row shot"><span class="num">0{i}</span><span class="mono">{time} s</span><b>{t}</b><div>{d}</div></div>')
note('<b>回看 V03-04</b>　门把声是否先于抬头？从 V03-06 切到下一条，右手和视线能否接上？记录问题秒数。本页为虚构文字拆解，正式项目逐格配已审全彩图。')
end()
start(6,'05　 /　 REVISION LOG','客户说，晚一点抬头','R01-01　 /　 初剪 v01　 /　 00:25–00:27　 /　 V03-04')
note('<b>客服回复示例</b>　“这轮我们把员工抬头的时间往后调，保留老板入场和原台词。这一段还有其他意见吗？汇总后我们会说明对工期和费用的影响，等您确认再改。”')
sub('01　锁定本轮范围','保留原话，逐项记来源版本、时码、镜号、目标、责任人和状态。意见冲突时请指定确认人统一。开工后新增意见另列下一轮。制作错误单列纠正，不自动扣减次数。费用、轮次与工期按订单，未约定先确认。')
sub('02　只改受影响的部分','本例保留原图，重审动作分镜和预演，再判断是否要重制 V03。字幕或 Logo 优先后期调整。换人、换装、换场景检查全部引用。改剧情回到剧本。复查相邻接戏和全片时码。')
sub('03　跟踪到客户验收','待确认 → 已确认范围 → 修改中 → 内部复核 → 客户复审 → 已关闭。未通过的事项沿用原编号转下轮，关闭时附验收证据。')
sub('04　每次确认，单独存档','首稿、阶段确认、每轮范围和结果、锁稿均用新版本目录。保存 PDF、离线 HTML、可编辑 Markdown 与签认证据。资料不全仅出当期确认书。')
h.append('<div style="margin-top:14px;border-top:1px solid;padding-top:14px"><b>客户册</b>　创意、剧本、美术、分镜、必要路线、修改前后对比与签认页。<br><b>导演册</b>　另存参数、资产、提示词、单条视频与审片记录，外发前检查图文。<br><b>结项</b>　汇总历次决定和未结项。书面验收、高清文件送达、工程归档齐备后关闭。</div>')
end()
html=base.with_suffix('.html')
html.write_text('\n'.join(h))
with tempfile.TemporaryDirectory() as tmp:
 subprocess.run(['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','--headless','--user-data-dir='+tmp,'--no-pdf-header-footer','--print-to-pdf='+str(base.with_suffix('.pdf')),html.as_uri()],check=True,stderr=subprocess.DEVNULL)
