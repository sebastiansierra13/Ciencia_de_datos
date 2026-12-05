"""Genera el PDF individual con portada y tres enlaces activos."""
from pathlib import Path
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
LINKS=[
    ('01', 'Consultas NoSQL en MongoDB', 'Archivo JavaScript con las 40 consultas desarrolladas y verificadas.',
     'https://github.com/sebastiansierra13/Ciencia_de_datos/blob/main/Talleres_NoSQL_Ecommerce/individual/taller_consultas.mongodb.js'),
    ('02', 'Modelos supervisados', 'Notebook ejecutado, exportado a HTML con código, métricas y figuras.',
     'https://sebastiansierra13.github.io/Ciencia_de_datos/Talleres_NoSQL_Ecommerce/individual/Taller_nosql.html'),
    ('03', 'Modelos no supervisados', 'Notebook ejecutado, exportado a HTML con segmentación, anomalías y PCA.',
     'https://sebastiansierra13.github.io/Ciencia_de_datos/Talleres_NoSQL_Ecommerce/individual/Taller_ML_no_supervisado.html')
]


def main():
    styles=getSampleStyleSheet()
    ink=HexColor('#1c323d');green=HexColor('#2a6256');grey=HexColor('#53636b')
    styles.add(ParagraphStyle(name='Kicker',fontName='Helvetica-Bold',fontSize=9,leading=14,textColor=green,spaceAfter=20))
    styles.add(ParagraphStyle(name='CoverTitle',fontName='Helvetica-Bold',fontSize=34,leading=39,textColor=ink,spaceAfter=24))
    styles.add(ParagraphStyle(name='Subtitle',fontName='Helvetica',fontSize=17,leading=24,textColor=grey,spaceAfter=34))
    styles.add(ParagraphStyle(name='Person',fontName='Helvetica-Bold',fontSize=18,leading=25,textColor=ink,spaceAfter=8))
    styles.add(ParagraphStyle(name='Info',fontName='Helvetica',fontSize=11,leading=18,textColor=grey,spaceAfter=12))
    styles.add(ParagraphStyle(name='SectionTitle',fontName='Helvetica-Bold',fontSize=23,leading=29,textColor=ink,spaceAfter=16))
    styles.add(ParagraphStyle(name='LinkTitle',fontName='Helvetica-Bold',fontSize=15,leading=20,textColor=ink,spaceAfter=8))
    styles.add(ParagraphStyle(name='URL',fontName='Helvetica',fontSize=9,leading=14,textColor=green,spaceAfter=26,splitLongWords=1))
    def footer(canvas,doc):
        w,h=A4
        canvas.setStrokeColor(HexColor('#d7dfdb'));canvas.line(55,53,w-55,53)
        canvas.setFont('Helvetica',8);canvas.setFillColor(grey)
        canvas.drawString(55,36,'Johan Sebastian Sierra Torres | 202624818 | Fase individual')
        canvas.drawRightString(w-55,36,str(doc.page))
    output=ROOT/'entrega/Entrega_Talleres_Individuales.pdf'
    doc=SimpleDocTemplate(str(output),pagesize=A4,rightMargin=55,leftMargin=55,topMargin=58,bottomMargin=76,
                         title='Entrega de talleres individuales - NoSQL y Machine Learning',author='Johan Sebastian Sierra Torres')
    flow=[Spacer(1,40),Paragraph('UPTC / CIENCIA DE DATOS',styles['Kicker']),
          Paragraph('Talleres individuales<br/>NoSQL y Machine Learning',styles['CoverTitle']),
          Paragraph('MongoDB Atlas - E-commerce<br/>Fase 1: actividades 1, 2 y 3',styles['Subtitle']),
          Spacer(1,44),Paragraph('Johan Sebastian Sierra Torres',styles['Person']),
          Paragraph('Código estudiantil: <b>202624818</b>',styles['Info']),
          Spacer(1,30),Paragraph('Especialización en Inteligencia Artificial<br/>Universidad Pedagógica y Tecnológica de Colombia',styles['Info']),
          Spacer(1,38),Paragraph('4 de diciembre de 2026',styles['Info']),PageBreak(),
          Paragraph('FASE 1 / ENTREGA INDIVIDUAL',styles['Kicker']),
          Paragraph('Acceso a los tres talleres',styles['SectionTitle']),
          Paragraph('Selecciona cada enlace para consultar el entregable público. Los dos informes HTML incluyen el código ejecutado, los resultados y las figuras.',styles['Info']),Spacer(1,18)]
    for numero,titulo,descripcion,url in LINKS:
        flow.append(KeepTogether([Paragraph(numero+'  '+titulo,styles['LinkTitle']),
            Paragraph(descripcion,styles['Info']),
            Paragraph(f'<link href="{url}" color="#2a6256"><u>{url}</u></link>',styles['URL'])]))
    flow.extend([Spacer(1,5),Paragraph('Alcance y reproducibilidad',styles['LinkTitle']),
          Paragraph('Desarrollo sobre ecommerce_taller: 300 clientes, 1.500 órdenes y 80 productos. Se incluyen notebooks, consultas, métricas, artefactos y aplicaciones de los talleres individuales. Las carpetas grupales están reservadas, sin desarrollo del proyecto grupal.',styles['Info']),
          Paragraph('Las credenciales y la instantánea original permanecen locales y excluidas de Git. Los notebooks registran fecha de extracción y huella SHA-256. Fuente de los enunciados: repositorio jaen121/taller-nosql-ecommerce.',styles['Info'])])
    doc.build(flow,onFirstPage=footer,onLaterPages=footer)
    reader=PdfReader(output)
    urls=set()
    for page in reader.pages:
        for ref in page.get('/Annots',[]):
            a=ref.get_object().get('/A',{})
            if a.get('/URI'):urls.add(a['/URI'])
    assert len(reader.pages)==2
    assert urls=={x[3] for x in LINKS}
    text='\n'.join(p.extract_text() for p in reader.pages)
    assert '202624818' in text and 'Johan Sebastian Sierra Torres' in text
    print('PDF generado: dos páginas, tres destinos únicos de hipervínculo, nombre y código verificados.')


if __name__=='__main__':main()
