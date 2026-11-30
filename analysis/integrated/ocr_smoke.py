"""Generate a synthetic prescription image without patient information and test OCR."""
import struct,zlib,binascii
from pathlib import Path
import app
FONT={
'M':['10001','11011','10101','10101','10001','10001','10001'],
'E':['11111','10000','10000','11110','10000','10000','11111'],
'T':['11111','00100','00100','00100','00100','00100','00100'],
'F':['11111','10000','10000','11110','10000','10000','10000'],
'O':['01110','10001','10001','10001','10001','10001','01110'],
'R':['11110','10001','10001','11110','10100','10010','10001'],
'I':['11111','00100','00100','00100','00100','00100','11111'],
'N':['10001','11001','11001','10101','10011','10011','10001']}
w,h=800,150
pixels=[bytearray([255]*w) for _ in range(h)]
for i,c in enumerate('METFORMIN'):
    for y,row in enumerate(FONT[c]):
        for x,b in enumerate(row):
            if b=='1':
                for dy in range(10):pixels[35+y*10+dy][35+i*70+x*10:35+i*70+x*10+10]=bytes(10)
def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',binascii.crc32(kind+data)&0xffffffff)
data=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,0,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(b'\0'+row for row in pixels)))+chunk(b'IEND',b'')
Path(__file__).with_name('ocr_fixture.png').write_bytes(data)
result=app.ocr(data)
assert 'METFORMIN' in result['text'].upper(),result
assert result['confirmation_required']
print('Real Tesseract OCR:',result)
