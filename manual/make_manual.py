from PIL import Image, ImageDraw, ImageFont
import json, os

out_dir = 'manual/images'
os.makedirs(out_dir, exist_ok=True)

with open('manual/db_proof.json','r',encoding='utf-8') as f:
    data = json.load(f)

W,H = 1400, 900
BG = (246,249,248)
CARD = (255,255,255)
LINE = (219,229,225)
DARK = (31,45,42)
MUTED = (100,120,115)
GREEN = (31,106,84)
GREEN_SOFT = (231,242,238)
RED = (201,69,69)
RED_SOFT = (253,235,236)
AMBER = (196,122,26)
WHITE=(255,255,255)

font_candidates = [
    r'C:\Windows\Fonts\msjh.ttc',
    r'C:\Windows\Fonts\msjhbd.ttc',
    r'C:\Windows\Fonts\msjh.ttc',
    r'C:\Windows\Fonts\kaiu.ttf',
    r'C:\Windows\Fonts\mingliu.ttc',
    r'C:\Windows\Fonts\segoeui.ttf',
    r'C:\Windows\Fonts\arial.ttf',
]
font_path = None
for p in font_candidates:
    if os.path.exists(p):
        font_path = p
        break

def F(size, bold=False):
    try:
        if font_path and font_path.lower().endswith('.ttc'):
            idx = 1 if bold else 0
            return ImageFont.truetype(font_path, size, index=idx)
        return ImageFont.truetype(font_path, size) if font_path else ImageFont.load_default()
    except Exception:
        try:
            return ImageFont.truetype(font_path, size, index=0)
        except Exception:
            return ImageFont.load_default()

FTitle = F(38, True)
FH2 = F(26, True)
FBody = F(20)
FSmall = F(17)
FTiny = F(15)
FMono = F(17)

def draw_base(page_no, title, subtitle):
    img = Image.new('RGB',(W,H),BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0,0,W,110], fill=(31,58,52))
    d.rectangle([0,110,W,116], fill=(127,198,168))
    d.text((50,28), '土木工地日常行政與材料進出貨管理系統', font=FH2, fill=(234,248,243))
    d.text((50,66), '操作說明書 / Operation Manual', font=FSmall, fill=(170,205,194))
    d.text((W-150,40), f'第 {page_no} / 5 頁', font=FSmall, fill=(220,238,232))
    d.text((50,140), title, font=FTitle, fill=DARK)
    d.text((50,188), subtitle, font=FBody, fill=MUTED)
    d.line([(50,225),(W-50,225)], fill=LINE, width=2)
    return img,d

def card(d, x,y,w,h, title=None):
    d.rounded_rectangle([x,y,x+w,y+h], radius=14, fill=CARD, outline=LINE, width=2)
    if title:
        d.text((x+20,y+16), title, font=FH2, fill=DARK)
        d.line([(x+20,y+54),(x+w-20,y+54)], fill=LINE, width=1)
        return y+70
    return y+20

def table(d, x,y, col_widths, headers, rows, row_h=36, header_h=38):
    total_w = sum(col_widths)
    d.rectangle([x,y,x+total_w,y+header_h], fill=(245,248,247), outline=LINE)
    cx=x
    for i,h in enumerate(headers):
        d.rectangle([cx,y,cx+col_widths[i],y+header_h], outline=LINE)
        d.text((cx+8,y+9), str(h), font=FTiny, fill=(73,96,90))
        cx+=col_widths[i]
    cy=y+header_h
    for r_i,row in enumerate(rows):
        row_text = ' '.join(str(c) for c in row)
        bg = (255,248,248) if ('低於' in row_text or 'LOW' in row_text) else ((252,253,253) if r_i%2==0 else WHITE)
        d.rectangle([x,cy,x+total_w,cy+row_h], fill=bg, outline=LINE)
        cx=x
        for i,cell in enumerate(row):
            d.rectangle([cx,cy,cx+col_widths[i],cy+row_h], outline=LINE)
            txt=str(cell)
            color = RED if ('低於' in txt or txt=='未對帳') else (GREEN if txt in ('正常','已對帳','收入') else (AMBER if txt=='支出' else DARK))
            # clip text
            max_chars = max(4, int(col_widths[i] / 9))
            d.text((cx+8,cy+8), txt[:max_chars], font=FTiny, fill=color)
            cx+=col_widths[i]
        cy+=row_h
    return cy

# PAGE 1
img,d = draw_base(1, '系統簡介與啟動方式', '本系統使用 Python Flask + SQLite 建立，用於工地日常行政與材料進出貨管理。')
y = card(d,50,245,1300,260,'1. 系統功能概覽')
items = [
    '• 四大模組（分頁切換）：廠商管理 / 材料進出貨 / 零用金收支 / 機具租借，全部支援新增、查詢、修改、刪除。',
    '• 資料庫：單一 SQLite 檔案 site_admin.db，含 4 張資料表；vendors 與 materials_log 以 vendor_id 外鍵關聯。',
    '• 庫存警示：材料庫存 = 進貨數量 - 領料數量；低於安全庫存時自動顯示紅燈提醒叫料。',
    '• 進貨詳情：點擊任一筆進貨紀錄，自動顯示對應廠商資訊（聯絡人/電話/統編）、單價與對帳狀態，可切換已對帳/未對帳。',
    '• 預設測試資料：四張表各 5 筆；其中「水泥」「粗砂」故意低於安全庫存，用於測試紅燈。'
]
for i,t in enumerate(items):
    d.text((70,y+i*36), t, font=FBody, fill=DARK)

y2 = card(d,50,530,620,300,'2. 啟動方式')
steps = [
    '1) 安裝 Flask（若尚未安裝）：',
    '    python -m pip install flask',
    '2) 啟動系統：',
    '    cd "C:\\Users\\user\\Desktop\\AI作業\\作業7"',
    '    python app.py',
    '3) 瀏覽器開啟網址：',
    '    http://127.0.0.1:5000'
]
for i,t in enumerate(steps):
    color = GREEN if t.strip().startswith('http') or t.strip().startswith('python') or t.strip().startswith('cd') else DARK
    font = FMono if t.startswith('    ') else FBody
    d.text((70,y2+i*34), t, font=font, fill=color)

y3 = card(d,700,530,650,300,'3. 專案檔案結構')
files = [
    ('app.py', 'Flask 後端、資料庫初始化、CRUD API'),
    ('site_admin.db', 'SQLite 單檔資料庫（4 張資料表）'),
    ('templates/index.html', '前端頁面（四大模組分頁）'),
    ('static/style.css', '網頁介面樣式'),
    ('static/app.js', '前端互動邏輯（查詢/新增/修改/刪除）'),
    ('manual/', '本操作說明書與資料庫查詢證明'),
]
for i,(name,desc) in enumerate(files):
    d.text((720,y3+i*38), name, font=FMono, fill=GREEN)
    d.text((980,y3+i*38), desc, font=FSmall, fill=DARK)
img.save(os.path.join(out_dir,'page1_overview.png'))

# PAGE 2
img,d = draw_base(2, '資料庫結構與建檔證明', '顯示 site_admin.db 內 4 張資料表結構，以及 vendors 與 materials_log 的外鍵關聯。')
y = card(d,50,245,1300,110,'資料庫檔案與資料表')
d.text((70,y), f"資料庫檔案：site_admin.db   |   資料表：{', '.join(data['tables'])}", font=FBody, fill=DARK)
d.text((70,y+34), "外鍵關聯：materials_log.vendor_id  →  vendors.id  (ON DELETE RESTRICT)", font=FBody, fill=GREEN)

def schema_rows(tbl):
    rows=[]
    for c in data['schema'][tbl]:
        pk = 'PK' if c['pk'] else ''
        nn = 'NOT NULL' if c['notnull'] else ''
        dflt = str(c['dflt_value']) if c['dflt_value'] is not None else ''
        rows.append([c['name'], c['type'] or '-', pk, nn, dflt])
    return rows

y1 = card(d,50,380,620,220,'vendors（廠商表）')
table(d,70,y1,[150,90,50,90,120], ['欄位','型態','PK','限制','預設'], schema_rows('vendors'), row_h=30, header_h=32)
d.text((70,y1+32+30*7+6), '→ 被 materials_log.vendor_id 關聯', font=FTiny, fill=GREEN)

y2 = card(d,700,380,650,300,'materials_log（材料進出貨表）')
table(d,720,y2,[130,90,40,90,90], ['欄位','型態','PK','限制','預設'], schema_rows('materials_log'), row_h=26, header_h=30)
d.text((720,y2+30+26*11+6), '★ vendor_id 為外鍵，關聯 vendors.id', font=FTiny, fill=RED)

y3 = card(d,50,630,620,210,'petty_cash（零用金收支表）')
table(d,70,y3,[120,100,40,110,120], ['欄位','型態','PK','限制','預設'], schema_rows('petty_cash'), row_h=28, header_h=30)

y4 = card(d,700,700,650,140,'equipment_rentals（機具租借表）')
table(d,720,y4,[150,100,40,110,120], ['欄位','型態','PK','限制','預設'], schema_rows('equipment_rentals'), row_h=28, header_h=30)
img.save(os.path.join(out_dir,'page2_schema.png'))

# PAGE 3
img,d = draw_base(3, '資料庫實際存入資料（查詢證明）', '以下為直接從 site_admin.db 查詢出的實際資料，證明資料已成功存入並可查詢。')
y = card(d,50,245,1300,235,'vendors 廠商表（5 筆）— SQL: SELECT * FROM vendors;')
rows = [[r['id'], r['name'], r['category'], r['contact'], r['phone'], r['tax_id'], r['rating']] for r in data['vendors']]
table(d,70,y,[50,160,130,100,150,120,70], ['ID','廠商名稱','工種分類','聯絡人','電話','統編','評價'], rows, row_h=34, header_h=36)

y2 = card(d,50,510,1300,330,'materials_log + vendors 關聯查詢（5 筆）— SQL: SELECT m.*, v.name... FROM materials_log m JOIN vendors v ON m.vendor_id=v.id;')
rows=[]
for r in data['materials_join']:
    rows.append([r['id'], r['date'], r['order_no'], r['material_name'], f"{r['in_qty']:.0f}", f"{r['out_qty']:.0f}", f"{r['stock']:.0f}", f"{r['safety_stock']:.0f}", f"${r['unit_price']:.0f}", r['vendor_name'], '已對帳' if r['reconciled'] else '未對帳', r['alert']])
table(d,70,y2,[35,95,135,95,45,45,45,60,55,110,65,120], ['ID','日期','進貨單號','材料','進貨','領料','庫存','安全庫存','單價','廠商(關聯)','對帳','庫存警示'], rows, row_h=34, header_h=36)
d.rounded_rectangle([70, y2+36+34*5+18, 1100, y2+36+34*5+52], radius=8, fill=RED_SOFT, outline=(242,201,204))
d.text((85, y2+36+34*5+24), '★ 驗證結果：水泥(庫存2 < 安全庫存10)、粗砂(庫存2 < 安全庫存5) 皆低於安全庫存 → 系統顯示紅燈警示。', font=FSmall, fill=RED)
img.save(os.path.join(out_dir,'page3_data_proof.png'))

# PAGE 4
img,d = draw_base(4, '資料庫實際存入資料（續）＋操作畫面說明', '零用金與機具租借表的實際查詢結果，並說明網頁操作重點。')
y = card(d,50,245,860,240,'petty_cash 零用金收支表（5 筆）— SQL: SELECT * FROM petty_cash;')
rows=[[r['id'],r['date'],r['type'],r['item'],f"${r['amount']:.0f}",r['handler'],r['note']] for r in data['petty_cash']]
table(d,70,y,[35,95,55,120,70,80,150], ['ID','日期','類型','項目','金額','經辦人','備註'], rows, row_h=32, header_h=34)

y2 = card(d,50,510,860,220,'equipment_rentals 機具租借表（5 筆）— SQL: SELECT * FROM equipment_rentals;')
rows=[[r['id'],r['equipment_name'],r['borrower'],r['borrow_date'],r['status']] for r in data['equipment_rentals']]
table(d,70,y2,[40,120,100,120,100], ['ID','機具名稱','借用人','借出日期','狀態'], rows, row_h=32, header_h=34)

y3 = card(d,940,245,410,485,'網頁操作重點')
tips = [
    ('材料進出貨頁', [
        '• 列表紅色列 = 低於安全庫存',
        '• 點擊任一筆 → 右側顯示廠商資訊',
        '  （聯絡人/電話/統編）與單價',
        '• 可按「標記為已對帳/未對帳」',
        '• 可搜尋、編輯、刪除',
    ]),
    ('廠商管理頁', [
        '• 新增/編輯/刪除廠商',
        '• 已被材料引用的廠商不可刪除',
        '  （外鍵保護）',
    ]),
    ('零用金/機具頁', [
        '• 零用金自動統計收入/支出/結餘',
        '• 機具可快速「標記歸還/借出」',
    ]),
]
yy = y3
for head, lines in tips:
    d.rounded_rectangle([960,yy,1330,yy+28], radius=6, fill=GREEN_SOFT, outline=(213,232,225))
    d.text((970,yy+4), head, font=FSmall, fill=GREEN)
    yy += 34
    for ln in lines:
        d.text((965,yy), ln, font=FTiny, fill=DARK)
        yy += 24
    yy += 8
img.save(os.path.join(out_dir,'page4_more_data.png'))

# PAGE 5
img,d = draw_base(5, '網頁畫面操作示意（材料進出貨/紅燈警示）', '示意實際執行畫面：可見紅燈警示、點選進貨紀錄後顯示廠商詳情與對帳狀態。')
bx,by,bw,bh = 50,245,1300,610
d.rounded_rectangle([bx,by,bx+bw,by+bh], radius=10, fill=(255,255,255), outline=LINE, width=2)
d.rectangle([bx,by,bx+bw,by+36], fill=(243,246,245))
d.text((bx+14,by+9), 'http://127.0.0.1:5000  — 土木工地日常行政與材料進出貨管理系統', font=FTiny, fill=MUTED)
d.rectangle([bx,by+36,bx+180,by+bh], fill=(31,58,52))
d.text((bx+20,by+56), '工地行政管理', font=FSmall, fill=(234,248,243))
for i,(name,active) in enumerate([('材料進出貨',True),('廠商管理',False),('零用金收支',False),('機具租借',False)]):
    yy = by+95+i*38
    if active:
        d.rectangle([bx+10,yy,bx+170,yy+30], fill=(52,88,80))
        d.rectangle([bx+10,yy,bx+14,yy+30], fill=(127,198,168))
        d.text((bx+24,yy+6), name, font=FTiny, fill=WHITE)
    else:
        d.text((bx+24,yy+6), name, font=FTiny, fill=(180,205,196))
mx = bx+200
d.text((mx,by+52), '材料進出貨管理', font=FH2, fill=DARK)
d.text((mx,by+84), '追蹤材料進出貨、庫存安全水位與請款對帳狀態。', font=FTiny, fill=MUTED)
dx,dy2,dw2,dh2 = mx+700, by+52, 360, 250
d.rounded_rectangle([dx,dy2,dx+dw2,dy2+dh2], radius=10, fill=(251,253,252), outline=LINE)
d.text((dx+14,dy2+12), '進貨紀錄詳情（點選後顯示）', font=FSmall, fill=DARK)
d.line([(dx+14,dy2+38),(dx+dw2-14,dy2+38)], fill=LINE)
details = [
    ('材料/單號','水泥 / PO-20260401-001'),
    ('廠商名稱','宏昌建材行（水泥/砂石）'),
    ('聯絡人 / 電話','陳志明 / 02-2345-6789'),
    ('統編','12345678'),
    ('單價','NT$ 165'),
    ('對帳狀態','未對帳（可切換）'),
    ('庫存','2 包  <  安全庫存 10 包  → 紅燈'),
]
for i,(k,v) in enumerate(details):
    d.text((dx+14,dy2+48+i*26), k+'：', font=FTiny, fill=MUTED)
    color = RED if ('紅燈' in v or '未對帳' in v) else DARK
    d.text((dx+140,dy2+48+i*26), v, font=FTiny, fill=color)

ty = by+320
d.text((mx,ty), '材料進出貨列表（紅燈 = 低於安全庫存，需叫料）', font=FSmall, fill=DARK)
headers = ['狀態','日期','單號','材料','進貨','領料','庫存','安全','單價','廠商','對帳']
cws = [90,78,120,75,50,50,55,55,60,100,60]
rows = [
    ['低於安全庫存','2026-04-06','PO-...-005','防水底漆','12','3','9','4','$780','明德油漆','未對帳'],
    ['正常','2026-04-05','PO-...-004','PVC水管','50','10','40','15','$320','合成五金','未對帳'],
    ['正常','2026-04-03','PO-...-003','#4鋼筋','120','40','80','30','$210','永興鋼鐵','已對帳'],
    ['低於安全庫存','2026-04-02','PO-...-002','粗砂','10','8','2','5','$850','大立砂石','未對帳'],
    ['低於安全庫存','2026-04-01','PO-...-001','水泥','20','18','2','10','$165','宏昌建材','未對帳'],
]
total_w=sum(cws)
d.rectangle([mx,ty+26,mx+total_w,ty+26+30], fill=(245,248,247), outline=LINE)
cx=mx
for i,h in enumerate(headers):
    d.rectangle([cx,ty+26,cx+cws[i],ty+26+30], outline=LINE)
    d.text((cx+5,ty+32), h, font=FTiny, fill=(73,96,90))
    cx+=cws[i]
cy2=ty+56
for ri,row in enumerate(rows):
    is_low = '低於' in row[0]
    bg = (255,244,244) if is_low else ((252,253,253) if ri%2==0 else WHITE)
    d.rectangle([mx,cy2,mx+total_w,cy2+30], fill=bg, outline=LINE)
    cx=mx
    for i,cell in enumerate(row):
        d.rectangle([cx,cy2,cx+cws[i],cy2+30], outline=LINE)
        txt=cell
        color = RED if (is_low and i in (0,6)) or (i==10 and cell=='未對帳') else (GREEN if (i==10 and cell=='已對帳') or (i==0 and not is_low) else DARK)
        d.text((cx+4,cy2+7), txt[:16], font=FTiny, fill=color)
        cx+=cws[i]
    dot_color = RED if is_low else (55,160,106)
    d.ellipse([mx+6,cy2+10,mx+16,cy2+20], fill=dot_color)
    cy2+=30

d.line([(mx+690,by+180),(dx,by+180)], fill=RED, width=2)
d.polygon([(dx,by+180),(dx-10,by+175),(dx-10,by+185)], fill=RED)
d.rounded_rectangle([mx+430,by+160,mx+685,by+198], radius=6, fill=(255,245,245), outline=(240,200,200))
d.text((mx+440,by+168), '點擊列表任一筆 → 顯示廠商詳情/對帳', font=FTiny, fill=RED)

d.rounded_rectangle([mx,ty+220,mx+620,ty+250], radius=6, fill=(255,245,245), outline=(240,200,200))
d.text((mx+10,ty+227), '紅燈列：水泥、粗砂（及防水底漆）庫存低於安全庫存，提醒叫料', font=FTiny, fill=RED)

img.save(os.path.join(out_dir,'page5_ui_walkthrough.png'))
print('images created')
