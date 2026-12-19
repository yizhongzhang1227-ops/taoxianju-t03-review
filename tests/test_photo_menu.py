"""Verify the independently printable A3 dish menu with only Python's standard library."""
import base64
import hashlib
import re
import struct
import unittest
import xml.etree.ElementTree as ET

from photo_menu import ASSETS, OUT, PHOTO_DIR, STEM, source
from store import MENU


class PhotoMenu(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = (OUT/(STEM+'.svg')).read_text(encoding='utf-8')
        cls.doc = ET.fromstring(cls.body)
        cls.slots = cls.doc.findall('.//*[@data-menu-slot]')

    def test_page(self):
        self.assertEqual(len(self.slots),8)
        self.assertEqual(self.doc.get('width'),'297mm')
        self.assertEqual(self.doc.get('height'),'420mm')
        text=''.join(self.doc.itertext())
        self.assertIn('参考价',text)
        self.assertIn('价格与供应以门店当天为准',text)
        self.assertNotIn('创新奖',text)
        self.assertFalse(self.doc.findall('.//{*}script'))

    def test_each_dish_uses_its_own_photo(self):
        thumbs=set()
        for i,card in enumerate(self.slots):
            with self.subTest(item=i+1):
                photos=card.findall('.//{*}image')
                self.assertEqual(len(photos),1)
                picture=card.find('.//*[@data-picture]')
                self.assertEqual(picture.get('data-picture'),ASSETS[i])
                self.assertIn('AI 生成',''.join(picture.itertext()))
                url=photos[0].get('{http://www.w3.org/1999/xlink}href')
                self.assertTrue(url.startswith('data:image/jpeg;base64,'))
                data=base64.b64decode(url.split(',')[1],validate=True)
                self.assertTrue(data.startswith(b'\xff\xd8\xff'))
                self.assertTrue(data==(PHOTO_DIR/(ASSETS[i]+'.jpg')).read_bytes())
                thumbs.add(hashlib.sha256(data).digest())
        self.assertEqual(len(thumbs),8)

    def test_shaomai_cards(self):
        for slot,dish in zip(self.slots[4:6],('财鱼烧麦','香菇烧麦')):
            self.assertEqual(slot.find('.//*[@data-category]').text,'烧麦')
            self.assertEqual(slot.find('.//*[@data-dish]').text,dish)
            self.assertEqual(slot.find('.//*[@data-price]').get('data-price'),dish)
            self.assertEqual(slot.find('.//*[@data-sold]').get('data-sold'),dish)

    def test_live_menu_mapping(self):
        for card,(name,price,category,*_) in zip(self.slots,MENU):
            with self.subTest(name=name):
                self.assertEqual(card.find('.//*[@data-dish]').text,name)
                self.assertEqual(card.find('.//*[@data-category]').text,category)
                value=card.find('.//*[@data-price]')
                self.assertEqual(value.get('data-price'),name)
                self.assertEqual(value.text,'¥ '+str(price))
                self.assertEqual(card.find('.//*[@data-sold]').get('data-sold'),name)
                self.assertEqual(card.find('.//*[@data-hint]').text,'示例搭配' if name=='酸梅汤' else None)

    def test_pdf_and_preview(self):
        stream=(OUT/(STEM+'.pdf')).read_bytes()
        self.assertTrue(stream.startswith(b'%PDF-'))
        self.assertTrue(stream.rstrip().endswith(b'%%EOF'))
        sizes=re.findall(br'/MediaBox\s*\[0 0 ([\d.]+) ([\d.]+)\]',stream)
        self.assertEqual(len(sizes),1)
        for points,mm in zip(sizes[0],(297,420)):
            self.assertAlmostEqual(float(points)*25.4/72,mm,delta=.4)
        with (OUT/(STEM+'.png')).open('rb') as fh:
            head=fh.read(24)
        self.assertEqual(head[:8],b'\x89PNG\r\n\x1a\n')
        self.assertEqual(struct.unpack('>II',head[16:24]),(1080,1528))

    def test_rebuild(self):
        self.assertTrue(self.body==source(),'全图菜单与资产不一致，请重新导出。')


if __name__=='__main__':
    unittest.main()
