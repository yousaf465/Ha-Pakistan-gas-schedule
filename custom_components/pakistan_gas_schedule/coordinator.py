"""Local minute calculations; rate-limited remote checks with durable fallback."""
from datetime import datetime, timedelta, date
import json
import logging
from html.parser import HTMLParser
from urllib.parse import urljoin
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.components import persistent_notification
from .schedule import PK, bundled, validate_record, parse_windows, boundaries, WEBSITES, https_url

_LOGGER = logging.getLogger(__name__)

class NoticeLinks(HTMLParser):
    def __init__(self, base):
        super().__init__()
        self.base, self.href, self.label, self.links = base, None, '', set()
    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.href, self.label = dict(attrs).get('href'), ''
    def handle_data(self, data):
        if self.href:
            self.label += data
    def handle_endtag(self, tag):
        if tag == 'a' and self.href:
            url = urljoin(self.base,self.href)
            text = (self.label+' '+url).lower()
            if https_url(url) and any(x in text for x in ('gas supply','gas-supply','load shedding','load-shedding','load management','load-management','gas timing','gas-timing','winter schedule','winter-schedule')):
                self.links.add(url)
            self.href = None

class GasCoordinator(DataUpdateCoordinator):
    def __init__(self,hass,entry):
        super().__init__(hass,_LOGGER,name=f'Gas schedule {entry.title}',update_interval=timedelta(minutes=1),config_entry=entry)
        self.entry = entry
        self.settings = {**entry.data,**entry.options}
        self.provider = self.settings['provider']
        self.store = Store(hass,1,f'pakistan_gas_schedule.{entry.entry_id}')
        self.saved = {}
        self.record = bundled(self.provider)

    async def async_load(self):
        self.saved = await self.store.async_load() or {}
        try:
            cached = validate_record(self.saved.get('record'),self.provider)
            if cached['revision'] >= self.record['revision'] and date.fromisoformat(cached['effective_date']) <= datetime.now(PK).date():
                self.record = cached
        except (ValueError, TypeError, KeyError):
            pass

    async def _download(self,url,limit):
        async with async_get_clientsession(self.hass).get(url,timeout=15,allow_redirects=False) as response:
            response.raise_for_status()
            if response.status != 200:
                raise ValueError(f'HTTP {response.status}')
            body = bytearray()
            async for chunk in response.content.iter_chunked(16384):
                body.extend(chunk)
                if len(body)>limit:
                    raise ValueError('Response too large')
            return bytes(body)

    async def _check(self,now):
        self.saved['last_attempt'] = now.isoformat()
        await self.store.async_save(self.saved)
        failures = []
        try:
            raw = await self._download(WEBSITES[self.provider],2_000_000)
            parser = NoticeLinks(WEBSITES[self.provider])
            await self.hass.async_add_executor_job(parser.feed,raw.decode('utf-8',errors='replace'))
            old = self.saved.get('notice_links')
            if old is not None and set(old)!=parser.links:
                self.saved['review_pending'] = True
            self.saved['notice_links'] = sorted(parser.links)
            self.saved['notice_status'] = 'checked' if parser.links else 'no matching links'
        except Exception as err:
            failures.append(f'Official website: {type(err).__name__}')
            self.saved['notice_status'] = 'failed'
        feed = self.settings.get('feed_url','')
        if feed:
            try:
                raw = await self._download(feed,256_000)
                payload = json.loads(raw)
                if payload.get('schema') != 1 or not isinstance(payload.get('records'),list):
                    raise ValueError('Invalid feed')
                records = [validate_record(r,self.provider) for r in payload['records'] if r.get('provider') == self.provider]
                eligible = [r for r in records if date.fromisoformat(r['effective_date']) <= now.date()]
                if not eligible:
                    raise ValueError('No active provider record')
                candidate = max(eligible,key=lambda r:r['revision'])
                if any(r['revision']==candidate['revision'] and r!=candidate for r in eligible):
                    raise ValueError('Conflicting feed records')
                if candidate['revision'] < self.record['revision'] or date.fromisoformat(candidate['effective_date']) < date.fromisoformat(self.record['effective_date']):
                    raise ValueError('Stale feed')
                if candidate['revision']==self.record['revision'] and candidate!=self.record:
                    raise ValueError('Conflicting revision')
                self.record = candidate
                self.saved['record'] = candidate
                self.saved['last_success'] = now.isoformat()
                self.saved['feed_status'] = 'validated'
            except Exception as err:
                failures.append(f'Reviewed feed: {type(err).__name__}')
                self.saved['feed_status'] = 'failed'
        else:
            self.saved['feed_status'] = 'not configured'
        self.saved['error'] = '; '.join(failures)
        await self.store.async_save(self.saved)

    async def _async_update_data(self):
        now = datetime.now(PK)
        manual = self.settings.get('manual_windows','').strip()
        auto = self.settings.get('automatic',True) and not manual
        last = self.saved.get('last_attempt')
        if auto and (not last or now-datetime.fromisoformat(last)>=timedelta(days=1)):
            await self._check(now)
        windows = parse_windows(manual or self.record['windows'])
        active,next_on,next_off = boundaries(windows,now)
        review = not manual and (self.saved.get('review_pending',False) or now.date()>=date.fromisoformat(self.record['review_date']))
        error = self.saved.get('error','') if auto else ''
        note_id = f'gas_schedule_{self.entry.entry_id}'
        message = ' '.join(x for x in (error, 'Review the latest official schedule; stored timings are not proof of actual supply.' if review else '') if x)
        if message != getattr(self,'_last_note',None):
            if message:
                persistent_notification.async_create(self.hass,message,title=f'Gas schedule: {self.entry.title}',notification_id=note_id)
            else:
                persistent_notification.async_dismiss(self.hass,note_id)
            self._last_note = message
        return {'active':active,'next_on':next_on,'next_off':next_off,'hours':sum(b-a for a,b in windows)/60,'windows':windows,'schedule':manual or self.record['windows'],'source':'manual' if manual else ('reviewed cache' if self.saved.get('record') else 'bundled'),'source_url':None if manual else self.record['source'],'effective_date':None if manual else self.record['effective_date'],'review':review,'error':error,'last_check':datetime.fromisoformat(last) if (last:=self.saved.get('last_attempt')) else None,'last_success':datetime.fromisoformat(self.saved['last_success']) if self.saved.get('last_success') else None,'notice_status':self.saved.get('notice_status','not checked'),'feed_status':self.saved.get('feed_status','not checked')}
