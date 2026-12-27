from datetime import datetime,timedelta
from homeassistant.components.calendar import CalendarEntity,CalendarEvent
from .entity import GasEntity
from .schedule import PK,events

async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([GasCalendar(entry.runtime_data,'calendar','Gas supply calendar')])

class GasCalendar(GasEntity,CalendarEntity):
    @property
    def event(self):
        now = datetime.now(PK)
        return next(iter(self._events(now,now+timedelta(days=2))),None)
    def _events(self,start,end):
        return [CalendarEvent(start=a,end=b,summary='Scheduled gas supply',description='Published or manually configured window; actual pressure is not measured.') for a,b in events(self.coordinator.data['windows'],start,end)]
    async def async_get_events(self,hass,start_date,end_date):
        return self._events(start_date,end_date)
