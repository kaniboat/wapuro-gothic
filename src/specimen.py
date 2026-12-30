"""Print actual OTF outlines in a three-page A4 specimen, then rasterize with Poppler."""
from functools import lru_cache
from pathlib import Path
import subprocess

import freetype as ft
import uharfbuzz as hb
from pypdf import PdfReader
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

W, H = 1000, 1000 * A4[1] / A4[0]
INK, RED, PAPER, LIGHT = '#142E3D', '#B53B23', '#FFFEF8', '#DBE4E3'
REG, TALL, WIDE = 'Regular', 'TateBaikaku', 'YokoBaikaku'
OUTPUT = Path('output/pdf/WapuroGothic-1.200.pdf')


@lru_cache
def load(style):
    file = Path(f'release/WapuroGothic-{style}.otf')
    return ft.Face(str(file)), hb.Font(hb.Face(file.read_bytes()))


class Page:
    def __init__(self, pdf, number, title):
        self.c = pdf
        self.c.scale(A4[0] / W, A4[0] / W)
        self.box(0, 0, W, H, PAPER)
        for x in [36, W - 36]:
            self.c.setFillColor(HexColor(LIGHT))
            for y in range(32, 1400, 45):
                self.c.circle(x, H - y, 7, fill=1, stroke=0)
        self.box(80, 61, 15, 23, RED)
        self.text('ワープロゴシック', 109, 81, 22)
        self.text(title, 920, 81, 20, anchor=1)
        self.line(106, 4)
        self.line(1302, 2)
        self.text('WAPURO GOTHIC    /    VER. 1.200    /    24 DOT', 80, 1351, 20)
        self.text(f'0{number}  /  03', 920, 1351, 22, color=RED, anchor=1)

    def box(self, x, y, w, h, color):
        self.c.setFillColor(HexColor(color))
        self.c.rect(x, H-y-h, w, h, fill=1, stroke=0)

    def line(self, y, weight=1, color=INK):
        self.box(80, y, 840, weight, color)

    def text(self, s, x, y, size, style=REG, color=INK, anchor=0, vertical=False):
        face, font = load(style)
        b = hb.Buffer()
        b.add_str(s)
        b.guess_segment_properties()
        b.language = 'ja'
        b.direction = 'ttb' if vertical else 'ltr'
        hb.shape(font, b)
        scale = size / face.units_per_EM
        x -= anchor * scale * sum(p.x_advance for p in b.glyph_positions)
        self.c.setFillColor(HexColor(color))
        for gi, p in zip(b.glyph_infos, b.glyph_positions):
            if not gi.codepoint:
                raise ValueError(s)
            face.load_glyph(gi.codepoint, ft.FT_LOAD_NO_SCALE)
            outline = face.glyph.outline
            points = [(x + (u+p.x_offset)*scale, H-y+(v+p.y_offset)*scale)
                      for u, v in outline.points]
            path = self.c.beginPath()
            start = 0
            for end in outline.contours:
                path.moveTo(*points[start])
                for point in points[start+1:end+1]:
                    path.lineTo(*point)
                path.close()
                start = end + 1
            if points:
                assert all(58 < u < W-58 and 40 < v < H-40 for u,v in points), s
                self.c.drawPath(path, fill=1, stroke=0, fillMode=1)
            x += scale*p.x_advance
            y -= scale*p.y_advance


def styles(pdf):
    p = Page(pdf, 1, '印字見本　／　通常と倍角')
    p.text('三つの印字モード', 80, 217, 68)
    p.text('同じ文字を、同じ指定サイズで組んでいます。', 82, 277, 28, color=RED)
    for y, label, measure, style, base in [
            (342, '通常', '原寸', REG, 456),
            (530, '縦倍角', '高さ 200%', TALL, 703),
            (780, '横倍角', '幅 200%', WIDE, 895)]:
        p.line(y, 2)
        p.text(label, 81, y+60, 32, color=RED)
        p.text(measure, 82, y+98, 22)
        p.text('春の臨時列車', 254, base, 55, style)
    p.line(968, 2)
    p.text('全角と半角', 81, 1036, 27, color=RED)
    p.text('ＡＢＣ１２３　アイウエオ　ワープロ', 254, 1036, 35)
    p.text('ABC123  ｱｲｳｴｵ  ﾜｰﾌﾟﾛ', 254, 1093, 35)
    p.text('仮名と漢字', 81, 1190, 27, color=RED)
    p.text('ぱぴぷぺぽ　きっぷ　ガラス　ホーム', 254, 1190, 35)
    p.text('春夏秋冬　停車駅　機関車　鷹　鬱', 254, 1247, 35)
    pdf.showPage()


def timetable(pdf):
    p = Page(pdf, 2, '横組み　／　時刻表')
    p.text('花見線　春の臨時ダイヤ', 80, 171, 28, color=RED)
    p.text('四月一日〜十五日', 920, 171, 25, anchor=1)
    p.text('列車時刻表', 78, 297, 80, WIDE)
    p.text('下り　桜町発　湖畔公園ゆき', 80, 371, 37)
    p.text('単位　時・分', 920, 370, 22, anchor=1)
    p.box(80, 411, 840, 68, INK)
    xs = [175, 352, 510, 670, 837]
    for i, name in enumerate(['列車種別', '桜町', '川沿い', '花見坂', '湖畔公園']):
        p.text(name, xs[i], 456, 27, color=PAPER, anchor=.5)
    rows = [
        ('普通','08:05','08:12','08:20','08:32'),
        ('快速','08:30','↓','08:41','08:50'),
        ('普通','09:05','09:12','09:20','09:32'),
        ('臨時','09:30','09:37','09:45','09:57'),
        ('普通','10:05','10:12','10:20','10:32'),
        ('快速','10:30','↓','10:41','10:50'),
        ('普通','11:05','11:12','11:20','11:32')]
    for i, row in enumerate(rows):
        y = 479 + i*76
        for x, s in zip(xs, row):
            p.text(s, x, y+51, 36, color=RED if i==3 else INK, anchor=.5)
        p.line(y+76, 2 if i==6 else 1)
    for x in [270,431,590,750]:
        p.box(x, 479, 1, 532, INK)
    p.text('↓ は通過駅です。赤字の列車は土曜・日曜のみ運転します。', 80, 1066, 25)
    p.text('ご案内', 80, 1208, 39, TALL, RED)
    p.text('花見坂駅の改札を出て、右手が桜並木です。', 240, 1164, 30)
    p.text('お帰りのきっぷは先にお求めください。', 240, 1218, 30)
    p.text('※ 組版用の架空の路線・時刻です。', 920, 1271, 19, anchor=1)
    pdf.showPage()


def story(pdf):
    p = Page(pdf, 3, '縦組み　／　小さな随筆')
    p.box(716, 162, 3, 1071, RED)
    p.text('花見坂の切符', 822, 167, 82, color=RED, vertical=True)
    p.text('春の車窓から', 822, 1017, 33, vertical=True)
    columns = [
        '　ホームの端で、小さな切符を拾った。',
        '「花見坂から桜町まで」と、紫色のインクで',
        '刷ってある。角の丸い、厚紙の切符だった。',
        '　ベンチの向こうに、ポケットを何度も',
        'たたいている女の子がいる。',
        '「これ、きみのかな？」',
        '「あっ、よかった……」',
        '　両手で受け取ると、今度はぎゅっと',
        '握りしめた。やがて、電車の窓いっぱいに',
        '映った桜が、ゆっくりと動きはじめた。']
    for i, s in enumerate(columns):
        p.text(s, 652-59*i, 167, 39, vertical=True)
    p.box(80, 1140, 600, 2, LIGHT)
    p.text('「　」　（　）　、。　っゃゅょ　ー　……', 81, 1221, 28)
    pdf.showPage()


def make():
    OUTPUT.parent.mkdir(exist_ok=True, parents=True)
    pdf = Canvas(str(OUTPUT), pagesize=A4, invariant=1, pageCompression=1)
    pdf.setTitle('ワープロゴシック 1.200　組版見本')
    pdf.setAuthor('Wapuro Gothic')
    for page in (styles, timetable, story):
        page(pdf)
    pdf.save()
    pages = PdfReader(OUTPUT).pages
    assert len(pages)==3 and all(abs(float(p.mediabox.width)-A4[0])<.01 for p in pages)
    for i, name in enumerate(['styles','timetable','story'], 1):
        subprocess.run(['pdftoppm','-png','-scale-to','1414','-f',str(i),'-l',str(i),
                        '-singlefile', str(OUTPUT), 'proofs/'+name], check=True)


if __name__=='__main__':
    make()
