"""Flatten only six visible fixture slides into a two- or three-page PDF."""
from pathlib import Path
import fitz,sys
root=Path(__file__).resolve().parent
src=fitz.open(sys.argv[1]if len(sys.argv)>1 else root/'.scratch/ppt/OF074-input.pdf')
assert len(src)==6
for count,label in [(3,'reference'),(2,'negative')]:
    out=fitz.open();base=root/'cases/OF074'/label;base.mkdir(exist_ok=True)
    for index in range(6//count):
        pg=out.new_page(width=595,height=842)
        pg.insert_text((43,37),'WORKSHOP   /   LEARNER COPY',fontsize=10,color=(.11,.34,.36))
        for j in range(count):
            n=index*count+j;y=70+int(730/count)*j
            b=src[n].get_pixmap(matrix=fitz.Matrix(.77,.77),alpha=False).tobytes('png')
            pg.insert_image(fitz.Rect(42,y,349,y+173),stream=b)
            pg.insert_text((42,y+190),f'Slide {n+1}',fontsize=10)
            for y1 in [25,60,95,130,165]:pg.draw_line((378,y+y1),(553,y+y1),color=(.72,.79,.79),width=.5)
        pg.insert_text((505,810),f'Page {index+1}',fontsize=10)
    out.save(base/'handout.pdf',deflate=True,garbage=3,no_new_id=True)
