from __future__ import annotations

import io
import math
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether,
)

# ── Renk Paleti ──────────────────────────────────────────────────────────────
C_BG        = colors.HexColor("#0f0f1a")   # Sayfa arka planı (koyu)
C_CARD      = colors.HexColor("#1a1d2e")   # Kart arka planı
C_ACCENT    = colors.HexColor("#7c3aed")   # Mor vurgu
C_ACCENT2   = colors.HexColor("#a78bfa")   # Açık mor
C_GREEN     = colors.HexColor("#10b981")   # Yeşil
C_YELLOW    = colors.HexColor("#f59e0b")   # Sarı
C_RED       = colors.HexColor("#ef4444")   # Kırmızı
C_TEXT      = colors.HexColor("#e2e8f0")   # Ana metin
C_TEXT2     = colors.HexColor("#94a3b8")   # İkincil metin
C_BORDER    = colors.HexColor("#2d3148")   # Kenarlık
C_WHITE     = colors.white

# ── Font Ayarları (Türkçe Karakter Desteği) ─────────────────────────────────
import os

try:
    # Windows sistemlerinde varsayılan Arial fontunu kullanarak Türkçe karakter sorununu (ı, ğ, ş vb.) çözer
    pdfmetrics.registerFont(TTFont('Arial', r'C:\Windows\Fonts\arial.ttf'))
    pdfmetrics.registerFont(TTFont('Arial-Bold', r'C:\Windows\Fonts\arialbd.ttf'))
    
    # Platypus'un <b> gibi HTML etiketlerinde fontu otomatik çevirebilmesi için Font Family kaydediyoruz
    registerFontFamily('Arial', normal='Arial', bold='Arial-Bold')
    
    FONT_NORMAL = 'Arial'
    FONT_BOLD = 'Arial-Bold'
except Exception as e:
    print("Font yukleme hatasi:", e)
    FONT_NORMAL = 'Helvetica'
    FONT_BOLD = 'Helvetica-Bold'

# Grade → renk
GRADE_COLORS = {
    "A": C_GREEN,
    "B": colors.HexColor("#3b82f6"),
    "C": C_YELLOW,
    "D": colors.HexColor("#f97316"),
    "F": C_RED,
}
GRADE_LABELS = {
    "A": "Mükemmel",
    "B": "İyi",
    "C": "Orta",
    "D": "Geliştirilmeli",
    "F": "Yetersiz",
}

PAGE_W, PAGE_H = A4
MARGIN_X = 20 * mm
MARGIN_Y = 20 * mm


# ── Yardımcı: skor → renk ────────────────────────────────────────────────────
def score_color(s: int) -> colors.Color:
    if s >= 7:
        return C_GREEN
    if s >= 5:
        return C_YELLOW
    return C_RED


# ── Canvas çizim yardımcıları ─────────────────────────────────────────────────
def draw_rounded_rect(c: canvas.Canvas, x, y, w, h, r=8, fill_color=None, stroke_color=None, stroke_width=1):
    """Yuvarlatılmış dikdörtgen çizer."""
    path = c.beginPath()
    path.moveTo(x + r, y)
    path.lineTo(x + w - r, y)
    path.arcTo(x + w - 2 * r, y, x + w, y + 2 * r, 270, 90)
    path.lineTo(x + w, y + h - r)
    path.arcTo(x + w - 2 * r, y + h - 2 * r, x + w, y + h, 0, 90)
    path.lineTo(x + r, y + h)
    path.arcTo(x, y + h - 2 * r, x + 2 * r, y + h, 90, 90)
    path.lineTo(x, y + r)
    path.arcTo(x, y, x + 2 * r, y + 2 * r, 180, 90)
    path.close()

    if fill_color:
        c.setFillColor(fill_color)
    if stroke_color:
        c.setStrokeColor(stroke_color)
        c.setLineWidth(stroke_width)

    if fill_color and stroke_color:
        c.drawPath(path, fill=1, stroke=1)
    elif fill_color:
        c.drawPath(path, fill=1, stroke=0)
    elif stroke_color:
        c.drawPath(path, fill=0, stroke=1)


def draw_progress_bar(c: canvas.Canvas, x, y, w, h, pct, bg=C_BORDER, fg=C_ACCENT):
    """Yatay ilerleme çubuğu."""
    draw_rounded_rect(c, x, y, w, h, r=h / 2, fill_color=bg)
    if pct > 0:
        bar_w = max(w * pct / 100, h)  # minimum dolgu = h (tam yuvarlak)
        draw_rounded_rect(c, x, y, bar_w, h, r=h / 2, fill_color=fg)


# ── Sayfa şablonu ─────────────────────────────────────────────────────────────
class PDFReport:
    """TechInterview AI mülakat raporu oluşturucu."""

    def __init__(self, buffer: io.BytesIO, report: dict, session_id: str):
        self.buffer = buffer
        self.report = report
        self.session_id = session_id
        self.evals = report.get("evaluations", [])
        self.avg = report.get("average_score", 0)
        self.grade = report.get("grade", "F")
        self.duration = int(report.get("duration_seconds", 0))

    # ── Stil fabrikası ────────────────────────────────────────────────────────
    def _style(self, **kw) -> ParagraphStyle:
        defaults = dict(
            fontSize=11,
            leading=16,
            textColor=C_TEXT,
            fontName=FONT_NORMAL,
            spaceAfter=0,
            spaceBefore=0,
            leftIndent=0,
            rightIndent=0,
        )
        defaults.update(kw)
        return ParagraphStyle("_", **defaults)

    # ── Header (her sayfada) ──────────────────────────────────────────────────
    def _on_page(self, canv: canvas.Canvas, doc):
        w, h = A4

        # Arka plan
        canv.setFillColor(C_BG)
        canv.rect(0, 0, w, h, fill=1, stroke=0)

        # Üst bar gradient simülasyonu (ince şerit)
        bar_h = 5
        canv.setFillColor(C_ACCENT)
        canv.rect(0, h - bar_h, w, bar_h, fill=1, stroke=0)

        # Logo / başlık
        canv.setFillColor(C_ACCENT)
        draw_rounded_rect(canv, MARGIN_X, h - 22 * mm, 9 * mm, 9 * mm, r=3, fill_color=C_ACCENT)
        canv.setFillColor(C_WHITE)
        canv.setFont(FONT_BOLD, 7)
        canv.drawCentredString(MARGIN_X + 4.5 * mm, h - 16.5 * mm, "AI")

        canv.setFillColor(C_WHITE)
        canv.setFont(FONT_BOLD, 13)
        canv.drawString(MARGIN_X + 11 * mm, h - 15.5 * mm, "TechInterview")
        canv.setFillColor(C_ACCENT2)
        canv.drawString(MARGIN_X + 11 * mm + 74, h - 15.5 * mm, " AI")

        # Tarih (sağ üst)
        canv.setFillColor(C_TEXT2)
        canv.setFont(FONT_NORMAL, 8)
        date_str = datetime.now().strftime("%d.%m.%Y")
        canv.drawRightString(w - MARGIN_X, h - 15 * mm, f"Mülakat Raporu  ·  {date_str}")

        # Ayırıcı çizgi
        canv.setStrokeColor(C_BORDER)
        canv.setLineWidth(0.5)
        canv.line(MARGIN_X, h - 25 * mm, w - MARGIN_X, h - 25 * mm)

        # Alt bilgi
        canv.setFillColor(C_TEXT2)
        canv.setFont(FONT_NORMAL, 7.5)
        canv.drawString(MARGIN_X, MARGIN_Y - 8, f"Oturum: {self.session_id[:16]}...")
        canv.drawRightString(w - MARGIN_X, MARGIN_Y - 8, f"Sayfa {canv.getPageNumber()}")
        canv.setStrokeColor(C_BORDER)
        canv.line(MARGIN_X, MARGIN_Y, w - MARGIN_X, MARGIN_Y)

    # ── Hero bölümü (ilk sayfa başı, canvas ile) ──────────────────────────────
    def _draw_hero(self, canv: canvas.Canvas):
        """İlk sayfanın üst kısmına grade kartı + özet istatistikleri çizer."""
        w = PAGE_W
        top = PAGE_H - 32 * mm  # header altı

        grade_color = GRADE_COLORS.get(self.grade, C_ACCENT)
        grade_label = GRADE_LABELS.get(self.grade, "Tamamlandı")

        card_x = MARGIN_X
        card_y = top - 52 * mm
        card_w = w - 2 * MARGIN_X
        card_h = 50 * mm

        # Kart arka planı
        draw_rounded_rect(canv, card_x, card_y, card_w, card_h, r=10,
                          fill_color=C_CARD, stroke_color=C_BORDER, stroke_width=0.5)

        # Gradient sol kenar
        canv.setFillColor(grade_color)
        canv.rect(card_x, card_y, 4, card_h, fill=1, stroke=0)

        # Grade dairesi
        cx = card_x + 36
        cy = card_y + card_h / 2
        r = 18
        canv.setFillColor(grade_color)
        canv.circle(cx, cy, r, fill=1, stroke=0)
        canv.setFillColor(C_WHITE)
        canv.setFont(FONT_BOLD, 22)
        canv.drawCentredString(cx, cy - 7, self.grade)

        # Başlık
        tx = card_x + 65
        canv.setFillColor(C_WHITE)
        canv.setFont(FONT_BOLD, 18)
        canv.drawString(tx, cy + 8, grade_label)
        canv.setFillColor(grade_color)
        canv.setFont(FONT_BOLD, 11)
        canv.drawString(tx, cy - 6, f"Ortalama Puan: {self.avg} / 10")
        canv.setFillColor(C_TEXT2)
        canv.setFont(FONT_NORMAL, 9)
        dur_m = self.duration // 60
        dur_s = self.duration % 60
        canv.drawString(tx, cy - 18, f"Toplam Süre: {dur_m}:{str(dur_s).zfill(2)}  ·  {len(self.evals)} Soru")

        # ── İstatistik kutuları ────────────────────────────────────────────────
        scores = [int(e.get("score", 0)) for e in self.evals]
        stats = [
            ("Ortalama", f"{self.avg}/10", grade_color),
            ("En Yüksek", f"{max(scores, default=0)}/10", C_GREEN),
            ("En Düşük", f"{min(scores, default=0)}/10", C_RED),
            ("Soru Sayısı", str(len(scores)), C_ACCENT2),
        ]

        box_y = card_y - 20 * mm
        box_w = (card_w - 3 * 4 * mm) / 4
        for i, (label, val, col) in enumerate(stats):
            bx = card_x + i * (box_w + 4 * mm)
            draw_rounded_rect(canv, bx, box_y - 16 * mm, box_w, 16 * mm, r=6,
                              fill_color=C_CARD, stroke_color=C_BORDER, stroke_width=0.5)
            canv.setFillColor(col)
            canv.setFont(FONT_BOLD, 16)
            canv.drawCentredString(bx + box_w / 2, box_y - 7 * mm, val)
            canv.setFillColor(C_TEXT2)
            canv.setFont(FONT_NORMAL, 8)
            canv.drawCentredString(bx + box_w / 2, box_y - 13 * mm, label)

    # ── Performans grafiği ────────────────────────────────────────────────────
    def _build_chart_table(self) -> Table | None:
        scores = [int(e.get("score", 0)) for e in self.evals]
        if not scores:
            return None

        MAX_BAR = 110  # pt cinsinden max genişlik

        data = []
        for i, s in enumerate(scores):
            col = score_color(s)
            bar_w = max(int(MAX_BAR * s / 10), 6)

            label_para = Paragraph(
                f"<font color='#94a3b8'>S{i+1}</font>",
                self._style(fontSize=9, alignment=1)
            )
            score_para = Paragraph(
                f"<font color='{col.hexval() if hasattr(col,'hexval') else '#e2e8f0'}'><b>{s}/10</b></font>",
                self._style(fontSize=9, alignment=2)
            )

            # Çubuk tablo içinde tablo
            bar_inner = Table(
                [[Paragraph("", self._style())]],
                colWidths=[bar_w],
                rowHeights=[8]
            )
            bar_inner.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), col),
                ("ROUNDEDCORNERS", [4]),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]))

            bar_bg = Table([[bar_inner, ""]], colWidths=[bar_w, MAX_BAR - bar_w], rowHeights=[8])
            bar_bg.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), C_BORDER),
                ("BACKGROUND", (0, 0), (0, -1), col),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]))

            data.append([label_para, bar_bg, score_para])

        t = Table(data, colWidths=[18, MAX_BAR, 38], rowHeights=[18] * len(data))
        t.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        return t

    # ── Ana oluşturucu ────────────────────────────────────────────────────────
    def build(self):
        doc = BaseDocTemplate(
            self.buffer,
            pagesize=A4,
            leftMargin=MARGIN_X,
            rightMargin=MARGIN_X,
            topMargin=33 * mm,
            bottomMargin=MARGIN_Y + 4 * mm,
        )

        frame = Frame(
            MARGIN_X, MARGIN_Y + 4 * mm,
            PAGE_W - 2 * MARGIN_X,
            PAGE_H - 33 * mm - MARGIN_Y - 4 * mm,
            id="main"
        )
        doc.addPageTemplates([
            PageTemplate(id="main", frames=[frame], onPage=self._on_page)
        ])

        s = self._style   # kısayol
        elements = []

        # ── Hero için boşluk (canvas ile çizildi) ─────────────────────────────
        # İlk sayfada hero bölümü için boşluk bırak
        elements.append(Spacer(1, 88 * mm))

        # ── Performans Grafiği ────────────────────────────────────────────────
        section_header_style = s(
            fontSize=13, fontName=FONT_BOLD,
            textColor=C_TEXT, spaceBefore=6, spaceAfter=8,
        )
        elements.append(Paragraph("Soru Bazlı Performans", section_header_style))

        chart = self._build_chart_table()
        if chart:
            # Grafik kartı
            chart_data = [[chart]]
            chart_card = Table(chart_data, colWidths=[PAGE_W - 2 * MARGIN_X - 16])
            chart_card.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), C_CARD),
                ("ROUNDEDCORNERS", [8]),
                ("BOX", (0, 0), (-1, -1), 0.5, C_BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ]))
            elements.append(chart_card)

        elements.append(Spacer(1, 8 * mm))

        # ── Değerlendirme Kartları ────────────────────────────────────────────
        elements.append(Paragraph("Detaylı Değerlendirme", section_header_style))

        for i, ev in enumerate(self.evals):
            sc = int(ev.get("score", 0))
            col = score_color(sc)
            hex_col = "#{:02X}{:02X}{:02X}".format(
                int(col.red * 255), int(col.green * 255), int(col.blue * 255)
            )

            q_text = (ev.get("question") or "").replace("<", "&lt;").replace(">", "&gt;")
            fb_text = (ev.get("feedback") or "").replace("<", "&lt;").replace(">", "&gt;")
            exp_text = (ev.get("expected_answer") or "").replace("<", "&lt;").replace(">", "&gt;")

            strong = ev.get("strong_points") or []
            missed = ev.get("missed_points") or []

            inner = []

            # Soru başlığı + skor satırı
            header_data = [[
                Paragraph(f"<b>Soru {i+1}</b>", s(fontSize=10, textColor=C_TEXT2)),
                Paragraph(
                    f"<font color='{hex_col}'><b>{sc}/10</b></font>",
                    s(fontSize=13, fontName=FONT_BOLD, alignment=2)
                ),
            ]]
            header_t = Table(header_data, colWidths=[
                PAGE_W - 2 * MARGIN_X - 16 - 60, 60
            ])
            header_t.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            inner.append(header_t)

            # Skor çubuğu
            bar_data = [[Paragraph("", s())]]
            bar_tbl = Table(bar_data, colWidths=[PAGE_W - 2 * MARGIN_X - 16 - 8], rowHeights=[5])
            bar_pct = sc * 10
            bar_tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), C_BORDER),
                ("ROUNDEDCORNERS", [2]),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]))
            inner.append(bar_tbl)
            inner.append(Spacer(1, 6))

            # Soru metni
            inner.append(Paragraph(q_text, s(fontSize=10, textColor=C_TEXT, leading=15)))
            inner.append(Spacer(1, 5))

            # Geri bildirim
            if fb_text:
                inner.append(Paragraph(
                    f"<font color='#94a3b8'>Geri Bildirim: </font>{fb_text}",
                    s(fontSize=9, leading=14)
                ))
                inner.append(Spacer(1, 5))

            # Beklenen cevap
            if exp_text:
                exp_para = Paragraph(
                    f"<font color='#94a3b8'>Beklenen Cevap: </font>{exp_text}",
                    s(fontSize=9, leading=14, textColor=C_TEXT2)
                )
                exp_wrap = Table([[exp_para]], colWidths=[PAGE_W - 2 * MARGIN_X - 16 - 16])
                exp_wrap.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0f1729")),
                    ("ROUNDEDCORNERS", [4]),
                    ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#1e3a5f")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]))
                inner.append(exp_wrap)
                inner.append(Spacer(1, 5))

            # Güçlü / Eksik noktalar
            tags = []
            for p in strong:
                p_clean = str(p).replace("<", "&lt;").replace(">", "&gt;")
                tags.append(Paragraph(
                    f"<font color='#10b981'>✓ {p_clean}</font>",
                    s(fontSize=8, textColor=C_GREEN, leading=13)
                ))
            for p in missed:
                p_clean = str(p).replace("<", "&lt;").replace(">", "&gt;")
                tags.append(Paragraph(
                    f"<font color='#ef4444'>✗ {p_clean}</font>",
                    s(fontSize=8, textColor=C_RED, leading=13)
                ))

            if tags:
                # İki sütunlu tag düzeni
                half = math.ceil(len(tags) / 2)
                left = tags[:half]
                right = tags[half:]
                if len(right) < len(left):
                    right.append(Paragraph("", s()))

                tag_rows = list(zip(left, right))
                col_w = (PAGE_W - 2 * MARGIN_X - 16 - 8) / 2
                tag_tbl = Table(tag_rows, colWidths=[col_w, col_w])
                tag_tbl.setStyle(TableStyle([
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 2),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 2),
                    ("TOPPADDING", (0, 0), (-1, -1), 2),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                ]))
                inner.append(tag_tbl)

            # Kart çerçevesi
            card_content = [[item] for item in inner]
            card_tbl = Table(
                card_content,
                colWidths=[PAGE_W - 2 * MARGIN_X - 16],
            )
            # Sol kenara renkli şerit için iki-sütun kart
            left_stripe = Table(
                [[""]],
                colWidths=[4],
                rowHeights=[None]
            )
            left_stripe.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), col),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]))

            card_inner_tbl = Table(
                card_content,
                colWidths=[PAGE_W - 2 * MARGIN_X - 4 - 12],
            )
            card_inner_tbl.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]))

            full_card_data = [[ left_stripe, card_inner_tbl ]]
            full_card = Table(full_card_data, colWidths=[4, PAGE_W - 2 * MARGIN_X - 4])
            full_card.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), C_CARD),
                ("BACKGROUND", (0, 0), (0, -1), col),
                ("BOX", (0, 0), (-1, -1), 0.5, C_BORDER),
                ("ROUNDEDCORNERS", [8]),
                ("LEFTPADDING", (1, 0), (1, -1), 10),
                ("RIGHTPADDING", (1, 0), (1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                ("LEFTPADDING", (0, 0), (0, -1), 0),
                ("RIGHTPADDING", (0, 0), (0, -1), 0),
            ]))

            elements.append(KeepTogether(full_card))
            elements.append(Spacer(1, 5 * mm))

        # ── Son dipnot ────────────────────────────────────────────────────────
        elements.append(Spacer(1, 4 * mm))
        elements.append(Paragraph(
            "Bu rapor TechInterview AI tarafindan otomatik olarak olusturulmustur.",
            s(fontSize=8, textColor=C_TEXT2, alignment=1)
        ))

        # Hero ilk sayfada canvas üzerinde çizilir
        def on_first_page(canv, doc):
            self._on_page(canv, doc)
            self._draw_hero(canv)

        doc.pageTemplates[0].onPage = lambda c, d: (
            self._on_page(c, d) or
            (self._draw_hero(c) if d.page == 1 else None)
        )

        doc.build(elements)
