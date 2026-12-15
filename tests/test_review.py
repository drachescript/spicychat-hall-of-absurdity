import tempfile
import unittest
from pathlib import Path
from editor.review import image_png, Workspace
from PIL import Image
import io

class ReviewTests(unittest.TestCase):
    def test_image_reencode(self):
        b=io.BytesIO()
        Image.new("RGB",(10,10),"red").save(b,"PNG")
        out=image_png(b.getvalue())
        self.assertTrue(out.startswith(b"\x89PNG"))
        with Image.open(io.BytesIO(out)) as im: self.assertEqual(im.size,(10,10))
    def test_bad_image(self):
        with self.assertRaises(Exception):image_png(b"<script>bad</script>")
