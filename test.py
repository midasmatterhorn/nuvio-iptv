import unittest
from build import safe
class Test(unittest.TestCase):
 def test_urls(self):
  for url in ['file:///tmp/a','http://localhost/a.m3u8','https://foo.com/a.m3u8?token=x','http://127.0.0.1/a.m3u8','rtsp://example.org/a','http://a:b@example.org/a.m3u8']:
   self.assertFalse(safe(url))
  self.assertTrue(safe('https://example.org/a.m3u8'))

import tempfile,os,json
from unittest.mock import patch
from pathlib import Path
import build
class Fixture(unittest.TestCase):
 def test_merge_exclude_and_international(self):
  with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,DATA=tmp):
   cwd=os.getcwd()
   os.environ.pop("GITHUB_ACTIONS",None)
   try:
    os.chdir(tmp)
    Path('artwork').mkdir()
    def put(k,v):Path(k+'.json').write_text(json.dumps(v))
    put('config',dict(json.loads((Path(cwd)/'config.json').read_text()),countries=[],exclude=[],excludeCategories=[],excludeChannels=[],categories=[],optional=[],pilot=False))
    put('countries',[dict(code='TR',name='Turkey')])
    put('categories',[dict(id='news',name='News')])
    put('logos',[dict(channel='other',in_use=True,url='https://example.org/a.png')])
    put('feeds',[dict(channel='a',id='hd',languages=['tur'],broadcast_area=['r/WW'])])
    ch=dict(id='a',name='News',country='TR',is_nsfw=False,categories=['news'],closed=None)
    put('channels',[ch,ch,dict(ch,id='b',is_nsfw=True),dict(ch,id='c',closed='2020')])
    s=dict(channel='a',feed='hd',url='https://example.org/a.m3u8',labels=[],referrer=None,user_agent=None,quality=None)
    put('streams',[s,s,dict(s,url='https://example.org/b.m3u8'),dict(s,channel='b'),dict(s,channel='c')])
    build.main()
    result=json.loads(Path('site/stats.json').read_text())
    self.assertEqual((result['channels'],result['streams'],len(result['catalogs'])),(1,2,2))
    put('channels',[{}])
    with self.assertRaises(ValueError):build.main()
   finally:os.chdir(cwd)

class Languages(unittest.TestCase):
 def test_bbc(self):
  rows=[{'id':'bbc'},{'id':'news'},{'id':'both'},{'id':'unknown'}]
  tabs=build.language_groups(rows,{'bbc':{'ara'},'news':{'eng'},'both':{'ara','eng'},'unknown':set()},['eng'])
  self.assertEqual(list(tabs),['eng','ara','und'])
  self.assertEqual(tabs['eng'],rows[1:3])
  self.assertEqual(tabs['ara'],[rows[0],rows[2]])
