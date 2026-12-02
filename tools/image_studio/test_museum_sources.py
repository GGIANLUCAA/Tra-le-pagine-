import io, tempfile, unittest
from pathlib import Path
from PIL import Image
from museum_sources import fetch

class Response:
    status_code=200
    def __init__(self,data=None,body=b''): self.data=data;self.body=body
    def json(self): return self.data
    def __enter__(self): return self
    def __exit__(self,*args): pass
    def iter_content(self,n): yield self.body
class Session:
    def __init__(self,license='CC0',host='openaccess-cdn.clevelandart.org'):
        self.license=license;self.host=host
    def get(self,url,**kwargs):
        if '/api/artworks/' in url: return Response({'data':{'accession_number':'1958.39','share_license_status':self.license,'images':{'print':{'url':f'https://{self.host}/image.jpg'}}}})
        b=io.BytesIO();Image.new('RGB',(800,600)).save(b,'JPEG');return Response(body=b.getvalue())
class Tests(unittest.TestCase):
    def test_license_hold(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'LICENSE'):fetch('1958.39',d,Session('unknown'))
    def test_host_hold(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'UNTRUSTED'):fetch('1958.39',d,Session(host='example.org'))
    def test_valid(self):
        with tempfile.TemporaryDirectory() as d:
            x=fetch('1958.39',d,Session());self.assertEqual(x['license'],'CC0');self.assertFalse(x['publish_enabled']);self.assertTrue((Path(d)/'1958.39/original.jpg').exists())
if __name__=='__main__':unittest.main()
