import unittest
from build import safe
class Test(unittest.TestCase):
 def test_urls(self):
  for url in ['file:///tmp/a','http://localhost/a.m3u8','https://foo.com/a.m3u8?token=x','http://127.0.0.1/a.m3u8','rtsp://example.org/a','http://a:b@example.org/a.m3u8']:
   self.assertFalse(safe(url))
  self.assertTrue(safe('https://example.org/a.m3u8'))
