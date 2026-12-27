"""Pure schedule validation and calculations (Pakistan local time)."""
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import urlparse
import re

PK = ZoneInfo('Asia/Karachi')
DEFAULT = '06:30-09:00,12:00-14:30,18:00-21:00'
PROVIDERS = {'sngpl': 'SNGPL', 'ssgc': 'SSGC'}
SOURCES = {
    'sngpl': 'https://www.sngpl.com.pk/download/FinalSNGPLCorporateBriefing2026.pdf',
    'ssgc': 'https://tribune.com.pk/story/2638606/ssgc-announces-winter-gas-supply-timings-for-consumers',
}
WEBSITES = {'sngpl': 'https://www.sngpl.com.pk/', 'ssgc': 'https://www.ssgc.com.pk/web/'}


def parse_windows(value):
    if not isinstance(value, str) or len(value) > 500:
        raise ValueError('Invalid schedule')
    if value.strip().lower() == 'none':
        return []
    if value.strip().lower() == 'all':
        return [(0, 1440)]
    def minutes(s):
        if s == '24:00':
            return 1440
        if not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d', s):
            raise ValueError('Use HH:MM')
        h, m = map(int, s.split(':'))
        return h * 60 + m
    result = []
    for window in value.split(','):
        start, end = map(minutes, window.strip().split('-'))
        if start == 1440 or start == end:
            raise ValueError('Invalid interval')
        if start < end:
            result.append((start, end))
        else:
            result.append((start, 1440))
            if end:
                result.append((0, end))
    merged = []
    for a, b in sorted(result):
        if merged and a < merged[-1][1]:
            raise ValueError('Overlapping intervals')
        if merged and a == merged[-1][1]:
            merged[-1] = (merged[-1][0], b)
        else:
            merged.append((a, b))
    return merged


def https_url(value):
    if not isinstance(value, str):
        return False
    u = urlparse(value)
    return u.scheme == 'https' and bool(u.hostname) and not u.username and not u.password


def validate_record(record, provider):
    if not isinstance(record, dict) or set(record) != {'provider','revision','effective_date','review_date','windows','source'}:
        raise ValueError('Unexpected record schema')
    if record['provider'] != provider or type(record['revision']) is not int or record['revision'] < 1:
        raise ValueError('Invalid provider or revision')
    effective = date.fromisoformat(record['effective_date'])
    review = date.fromisoformat(record['review_date'])
    if review <= effective:
        raise ValueError('Review date must follow effective date')
    if not https_url(record['source']):
        raise ValueError('HTTPS source required')
    parse_windows(record['windows'])
    return record


def bundled(provider):
    return {'provider':provider,'revision':1,'effective_date':'2026-11-04','review_date':'2027-03-01','windows':DEFAULT,'source':SOURCES[provider]}


def boundaries(windows, now):
    now = now.astimezone(PK)
    midnight = datetime.combine(now.date(), time(), PK)
    # Compare actual membership before/after each boundary, avoiding false midnight transitions.
    def active(at):
        minute = at.hour*60 + at.minute
        return any(a <= minute < b for a,b in windows)
    changes = []
    for offset in range(3):
        day = midnight + timedelta(days=offset)
        for m in sorted({0, *(v for interval in windows for v in interval)}):
            at = day + timedelta(minutes=m)
            if at > now and active(at) != active(at-timedelta(seconds=1)):
                changes.append((at,active(at)))
    return active(now), next((t for t,on in changes if on),None), next((t for t,on in changes if not on),None)


def events(windows, start, end):
    day = start.astimezone(PK).date() - timedelta(days=1)
    last = end.astimezone(PK).date()
    while day <= last:
        midnight = datetime.combine(day,time(),PK)
        for a,b in windows:
            begin,finish = midnight+timedelta(minutes=a),midnight+timedelta(minutes=b)
            if begin < end and finish > start:
                yield begin,finish
        day += timedelta(days=1)
