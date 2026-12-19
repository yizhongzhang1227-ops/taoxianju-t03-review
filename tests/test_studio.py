"""Static deliverable and editable-source checks for T03 #20, standard library only."""
import base64
import json
import re
import struct
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import store
import studio


class PrintStudio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = studio.OUT
        cls.catalog = json.loads((cls.base / 'catalog.json').read_text(encoding='utf8'))
        cls.items = cls.catalog['items']

    def svg(self, key):
        return ET.parse(self.base / (key+'.svg')).getroot()

    def test_formats(self):
        self.assertEqual([x['format'] for x in self.items], ['A2', 'A2', 'A3']+['PNG']*6)
        self.assertEqual(len({x['key'] for x in self.items}), 9)
        for item in self.items:
            with self.subTest(name=item['key']):
                art = self.svg(item['key'])
                self.assertEqual((art.get('width'),art.get('height')),{
                    'A2':('420mm','594mm'),'A3':('297mm','420mm'),'PNG':('1080','1440')
                }[item['format']])

    def test_print_pages(self):
        for item in self.items[:3]:
            with self.subTest(name=item['key']):
                stream=(self.base/(item['key']+'.pdf')).read_bytes()
                self.assertTrue(stream.startswith(b'%PDF-'))
                self.assertTrue(stream.rstrip().endswith(b'%%EOF'))
                sizes=re.findall(br'/MediaBox\s*\[0 0 ([\d.]+) ([\d.]+)\]',stream)
                self.assertEqual(len(sizes),1)
                expected=(420,594) if item['format']=='A2' else (297,420)
                for pt,mm in zip(sizes[0],expected):
                    self.assertAlmostEqual(float(pt)*25.4/72,mm,delta=.4)

    def test_image_dimensions(self):
        for item in self.items:
            with self.subTest(name=item['key']):
                with (self.base/(item['key']+'.png')).open('rb') as f:
                    head=f.read(24)
                self.assertEqual(head[:8],b'\x89PNG\r\n\x1a\n')
                self.assertEqual(struct.unpack('>II',head[16:24]),(1080,1440 if item['format']=='PNG' else 1528))

    def test_text_and_labels(self):
        for item in self.items:
            with self.subTest(name=item['key']):
                content=''.join(self.svg(item['key']).itertext())
                self.assertIn('AI 生成',content)
                self.assertIn('陶仙居',content)
                self.assertNotRegex(content+item['copy'],'最正宗|第一|疗效|功效|降血|抗癌|治愈')
        full=(self.base/'copy.txt').read_text(encoding='utf8')
        self.assertIn(self.catalog['post'],full)
        self.assertEqual(len({x['copy'] for x in self.items[3:]}),6)
        for item in self.items[3:]:
            self.assertIn('AI 生成',item['copy'])
            self.assertIn(item['copy'],full)

    def test_menu_consistency(self):
        prices={n.get('data-price'):n.text for n in self.svg('menu').iter() if n.get('data-price')}
        self.assertEqual(prices,{name:'¥ '+str(price) for name,price,*_ in store.MENU})
        self.assertEqual(self.catalog['menu'],[[n,p] for n,p,*_ in store.MENU])
        self.assertEqual(self.catalog['categories'],[item[2] for item in store.MENU])
        self.assertIn('参考价',''.join(self.svg('menu').itertext()))
        self.assertIn('酸梅汤示例搭配',''.join(self.svg('menu').itertext()))

    def test_shaomai_across_print_and_posts(self):
        names=['财鱼烧麦','香菇烧麦']
        self.assertEqual([row[0] for row in self.catalog['menu'][4:6]],names)
        self.assertEqual(self.catalog['categories'][4:6],['烧麦','烧麦'])
        self.assertEqual(self.catalog['items'][1]['title'],names[0])
        self.assertIn('SHAOMAI',''.join(self.svg('menu').itertext()))
        for product in names:
            self.assertIn(product,''.join(self.svg('menu').itertext()))
            self.assertIn(product,''.join(self.svg('note-6').itertext()))
            self.assertIn(product,(self.base/'copy.txt').read_text(encoding='utf8'))
        for asset in ('poster-2','note-1','note-3','note-5','note-6'):
            self.assertIn('烧麦',''.join(self.svg(asset).itertext()))
        self.assertIn('财鱼烧麦',self.catalog['post'])
        self.assertIn('烧麦',self.catalog['items'][5]['copy'])

    def test_story_and_award(self):
        self.assertEqual(len(self.catalog['sources']),3)
        self.assertIn('财鱼烧麦',''.join(self.svg('poster-2').itertext()))
        self.assertIn('鱼籽炸酱面',''.join(self.svg('poster-1').itertext()))
        for item in self.items:
            text=''.join(self.svg(item['key']).itertext())+item['copy']
            if '创新奖' in text:
                self.assertEqual(item['key'],'note-5')
                self.assertIn('陶仙居（鄱阳街店）',text)
                self.assertIn('重油烧麦',text)
                self.assertIn('2024',text)
            self.assertNotRegex(text,r'双份鱼籽|凉拌黄瓜|冰豆浆|清汤面|卤蛋|\d+号|\d+:\d+')
        self.assertIn('重油烧麦类创新奖',''.join(self.svg('note-5').itertext()))

    def test_editable_and_offline(self):
        for item in self.items:
            with self.subTest(name=item['key']):
                doc=self.svg(item['key'])
                self.assertGreater(len(doc.findall('.//{*}text')),5)
                self.assertFalse(doc.findall('.//{*}script'))
                names={'poster-1':['noodles'],'poster-2':['shaomei'],'note-1':['noodles','shaomei'],
                       'note-2':['detail'],'note-3':['shaomei']}.get(item['key'],[])
                images=doc.findall('.//{*}image')
                self.assertEqual(len(names),len(images))
                for name,im in zip(names,images):
                    src=im.get('{http://www.w3.org/1999/xlink}href','')
                    self.assertTrue(src.startswith('data:image/jpeg;base64,'))
                    self.assertEqual(base64.b64decode(src.split(',')[1]),(studio.WEB/'assets'/(name+'.jpg')).read_bytes())

    def test_rebuild_sources(self):
        with tempfile.TemporaryDirectory() as output:
            directory=Path(output)
            studio.build(directory)
            for file in directory.iterdir():
                self.assertTrue(file.read_bytes()==(self.base/file.name).read_bytes(),file.name+' 已变化，请重建物料。')


if __name__=='__main__':
    unittest.main()
