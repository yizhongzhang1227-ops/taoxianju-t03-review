"""Timed dine-in trials. Transient receipts share the real price and availability checks."""
import contextlib
import json
import secrets
import threading
import time
from urllib.parse import urlencode
import store

TTL = 600
class TimedTable:
    def __init__(self,clock=time.monotonic):
        self.clock=clock
        self.lock=threading.RLock()
        self.active=None
        self.history=[]
        self.serial=0

    def stop(self,t):
        if not t.get('stopped') and 'accepted' not in t:
            t['stopped']=True
            if t.get('ticket'):t['ticket']['status']='cancel'
        t.pop('owner',None)

    def expire(self):
        t=self.active
        if t and self.clock()-t['start']>TTL:
            self.stop(t)
            t['expired']=True

    def require(self,data):
        self.expire()
        t=self.active
        store.req(t and data.get('trial')==t['token'] and not t.get('expired') and not t.get('stopped'),'本次验收已结束，请让店主重新出示桌码。')
        return t

    def start(self,seat,base,via_lan):
        with self.lock:
            seat=store.table_number(seat,required=True)
            if self.active:
                if self.active.get('ticket') and 'accepted' not in self.active and not self.active.get('stopped'):
                    raise ValueError('上轮有待接验收单，请先接单或结束该轮。')
                self.stop(self.active)
            self.serial+=1
            key=secrets.token_hex(12)
            self.active=dict(token=key,seat=seat,base=base,lan=via_lan,start=self.clock(),
                date=store.now(),serial=self.serial,landings={})
            return self.state()

    def land(self,key,dev,via_lan):
        with self.lock:
            t=self.active
            if t and t['token']==key and bool(t['lan'])==bool(via_lan) and len(t['landings'])<48:
                t['landings'].setdefault(dev,self.clock())

    def state(self):
        with self.lock:
            self.expire()
            t=self.active
            if not t:return dict(active=False,history=self.history[-8:][::-1])
            result=dict(active=not (t.get('expired') or t.get('stopped')),seat=t['seat'],trial=t['token'],
                serial=t['serial'],created=t['date'],lan=t['lan'],client=t.get('client',''),
                wechat=t.get('wechat',False),iphone=t.get('iphone',False),
                url=t['base']+'?'+urlencode({'seat':t['seat'],'trial':t['token']}),
                ticket=t.get('ticket'),stopped=t.get('stopped',False),expired=t.get('expired',False),
                history=self.history[-8:][::-1])
            origin=t['start']
            result['elapsed']=round((t.get('accepted',self.clock())-origin)*1000)
            for key in ('landed','opened','ordered','seen','accepted'):
                result[key]=round((t[key]-origin)*1000) if key in t else None
            result['within']=result['accepted'] is not None and result['accepted']<=60000
            return result

    def handle(self,connect,a,d,dev,is_admin,ua='',via_lan=False):
        with self.lock:
            if a in ('trial.state','trial.stop','trial.seen','trial.accept'):
                if not is_admin:raise PermissionError
                if a=='trial.state':return self.state()
                t=self.require(d)
                if a=='trial.stop':
                    self.stop(t)
                    return self.state()
                store.req(t.get('ticket') and t['ticket']['id']==d.get('id'),'请刷新并核对验收单。')
                t.setdefault('seen',self.clock())
                if a=='trial.accept' and 'accepted' not in t:
                    t['accepted']=self.clock()
                    t['ticket']['status']='cooking'
                    record=self.state()
                    self.history.append({k:record[k] for k in ('created','seat','serial','lan','client','wechat','iphone','landed','opened','ordered','seen','accepted','within')})
                    self.history=self.history[-8:]
                return self.state()
            t=self.require(d)
            store.req(bool(via_lan)==t['lan'],'请从当前桌码打开验收菜单。')
            if a=='trial.open':
                store.req(store.table_number(d.get('seat'),True)==t['seat'],'桌号与验收码不一致，请重新扫码。')
                store.req(t.get('owner',dev)==dev,'该码已经被另一台设备使用，请重新开一轮。')
                if 'owner' not in t:
                    now=self.clock()
                    ua=ua.lower()
                    wechat='micromessenger/' in ua
                    iphone='iphone' in ua
                    kind=('iPhone' if iphone else '安卓' if 'android' in ua else '其他设备')
                    kind+=(' · 微信' if wechat else ' · 浏览器')
                    t.update(owner=dev,landed=t['landings'].get(dev,now),opened=now,client=kind,
                             wechat=wechat,iphone=iphone)
                return {'ok':True,'seat':t['seat']}
            if t.get('owner')!=dev:raise PermissionError
            if a=='mine':
                return dict(member=None,orders=[dict(t['ticket'])] if t.get('ticket') else [])
            if a!='order':raise PermissionError
            store.req(d.get('mode')=='堂食' and store.table_number(d.get('seat'),True)==t['seat'] and
                      store.table_number(d.get('scanSeat'),True)==t['seat'],'请按验收桌号提交堂食单。')
            store.req(not d.get('use'),'验收单不使用会员优惠')
            if t.get('ticket'):
                store.req(d.get('nonce')==t.get('nonce'),'本轮已有订单，请查看订单进度。')
                return dict(t['ticket'])
            # Never commit the trial. Same application code validates quantity, price and sold-out status.
            with contextlib.closing(connect()) as db:
                db.execute('BEGIN IMMEDIATE')
                try:
                    receipt=store.place(db,'trial:'+t['token'],d)
                finally:
                    db.rollback()
            receipt.update(id=900000+t['serial'],trial=True)
            t.update(ticket=receipt,nonce=d['nonce'],ordered=self.clock())
            return dict(receipt)

