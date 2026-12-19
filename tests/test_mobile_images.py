import unittest,sqlite3,base64
from unittest.mock import patch
from pathlib import Path
import server,store

class MobileImages(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.db.row_factory=sqlite3.Row
        store.init(self.db)
        self.item=dict(store.menu(self.db)[0],available=True)
        jpeg=(server.WEB/'assets/thumbs/detail.jpg').read_bytes()
        self.payload='data:image/jpeg;base64,'+base64.b64encode(jpeg).decode()
    def tearDown(self):
        self.db.close()
    def test_photo_required_for_new_item(self):
        with self.assertRaises(ValueError):
            store.update_menu(self.db,dict(self.item,id=0,name='今日试菜'))
        with self.assertRaises(ValueError):
            store.update_menu(self.db,dict(self.item,id=0,name='今日试菜',image='data:image/jpeg;base64,AA==',ai=True))
        self.assertEqual(len(store.menu(self.db)),8)
    def test_upload_and_price(self):
        row=store.update_menu(self.db,dict(self.item,image=self.payload,ai=True))['items'][0]
        self.assertTrue(row['photo'] and row['ai'])
        self.assertNotIn('jpeg',row)
        after=store.update_menu(self.db,dict(row,price=2200,available=False))['items'][0]
        self.assertEqual(row['photo'],after['photo'])
        self.assertIsNone(store.update_menu(self.db,dict(self.item,image='preset'))['items'][0]['photo'])
    def test_real_photo_label(self):
        x=store.update_menu(self.db,dict(self.item,id=0,name='新菜样本',image=self.payload,ai=False))['items'][-1]
        self.assertFalse(x['ai'])
        self.assertTrue(x['photo'])
        with self.assertRaises(PermissionError):store.handle(self.db,'menu.save',self.item,'guest',False)
    def test_thumbnail_sizes(self):
        names=['detail','crab','regan','spicy','shaomei','mushroom','fishsoup','plum']
        folder=server.WEB/'assets/thumbs'
        self.assertEqual(len({(folder/(n+'.jpg')).read_bytes() for n in names}),8)
        self.assertLess(sum((folder/(n+'.jpg')).stat().st_size for n in names),450000)
    def test_mac_uses_hardware_wifi(self):
        with patch.object(server.sys,'platform','darwin'),patch.object(server.subprocess,'check_output',return_value='Hardware Port: Wi-Fi\nDevice: en1\n') as _,patch.object(server.subprocess,'run') as r:
            r.return_value.returncode=0
            r.return_value.stdout='192.168.1.85\n'
            self.assertEqual(server.ip(),'192.168.1.85')
            self.assertEqual(r.call_args[0][0][-1],'en1')
            r.return_value.stdout='169.254.0.1\n'
            self.assertEqual(server.ip(),'')

