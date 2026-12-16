import os, re, json, time, unicodedata
from decimal import Decimal, ROUND_HALF_UP
from io import BytesIO
from xml.sax.saxutils import escape
import httpx
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from .schemas import Extracted

CATALOG = {
    'power_bi': {'nombre': 'Power BI corporativo', 'tarifa_hora_persona': '12.00'},
    'excel': {'nombre': 'Excel corporativo', 'tarifa_hora_persona': '8.00'},
    'python': {'nombre': 'Python para análisis de datos', 'tarifa_hora_persona': '15.00'},
}

def missing(d):
    return [k for k in ['servicio', 'participantes', 'modalidad', 'duracion_horas'] if d.get(k) is None]

def quote(d):
    if missing(d) or d['tipo'] != 'cotizacion':
        return {}
    rate = Decimal(CATALOG[d['servicio']]['tarifa_hora_persona'])
    base = rate * d['participantes'] * d['duracion_horas']
    # Reglas académicas del catálogo ficticio; no representa tarifario real.
    discount = Decimal('0.10') if d['participantes'] >= 50 else Decimal('0')
    net = (base * (1 - discount)).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
    igv = (net * Decimal('.18')).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
    return {'moneda': 'PEN', 'tarifa': str(rate), 'base': str(base.quantize(Decimal('.01'))),
            'descuento_porcentaje': str(discount * 100), 'subtotal': str(net), 'igv': str(igv),
            'total': str(net + igv), 'regla_version': 'catalogo-demo-v1',
            'condiciones': 'Precios ficticios. Disponibilidad sujeta a confirmación. Vigencia: 7 días. Presencial sin gastos de traslado.'}

from .extraction import extract_text, local_extract

def demo_extract(text):
    return local_extract(text)

def extract(text):
    return extract_text(text)

def pdf_bytes(r):
    out = BytesIO()
    doc = SimpleDocTemplate(out, title='Cotización NEXO', author='Andes Capacita', rightMargin=45, leftMargin=45)
    s = getSampleStyleSheet()
    story = [Paragraph('NEXO | Andes Capacita', s['Title']), Paragraph('Cotización académica',s['Heading2']),
             Paragraph(f'Cliente: {escape(r.cliente)}',s['BodyText']),
             Paragraph(f'Correo: {escape(r.email)}',s['BodyText']),
             Paragraph(f'Referencia: {r.id} · Versión {r.revision}',s['BodyText']), Spacer(1,18)]
    d,q = r.datos,r.quote
    rows = [['Concepto','Detalle'],['Servicio',CATALOG[d['servicio']]['nombre']],
            ['Participantes',str(d['participantes'])],['Modalidad',d['modalidad']],['Horas',str(d['duracion_horas'])],
            ['Fecha solicitada',d.get('fecha_solicitada') or 'Por confirmar'],
            ['Tarifa por hora/persona',f"S/ {q['tarifa']}"],['Base',f"S/ {q['base']}"],
            ['Descuento',q['descuento_porcentaje']+'%'],['Subtotal',f"S/ {q['subtotal']}"],
            ['IGV (18%)',f"S/ {q['igv']}"],['Total',f"S/ {q['total']}"]]
    rows = [[Paragraph(escape(c),s['BodyText']) for c in row] for row in rows]
    table = Table(rows, colWidths=[190,310])
    table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#dbeafe')),('GRID',(0,0),(-1,-1),.4,colors.lightgrey),('PADDING',(0,0),(-1,-1),9)]))
    story += [table,Spacer(1,18),Paragraph(escape(q['condiciones']),s['BodyText']),Spacer(1,10),
              Paragraph('Documento de demostración. No acredita disponibilidad ni contratación.',s['BodyText'])]
    doc.build(story)
    return out.getvalue()
