from homeassistant.components.sensor import SensorEntity, SensorDeviceClass
from homeassistant.const import UnitOfTime
from .entity import GasEntity

SENSORS = [
    ('next_on','Next scheduled supply',SensorDeviceClass.TIMESTAMP,None),
    ('next_off','Next scheduled closure',SensorDeviceClass.TIMESTAMP,None),
    ('hours','Daily scheduled supply',None,UnitOfTime.HOURS),
    ('schedule','Supply windows',None,None),
    ('source','Schedule source',None,None),
    ('effective_date','Schedule effective date',SensorDeviceClass.DATE,None),
    ('last_check','Last online check',SensorDeviceClass.TIMESTAMP,None),
    ('last_success','Last validated feed update',SensorDeviceClass.TIMESTAMP,None),
    ('notice_status','Official website status',None,None),
    ('feed_status','Reviewed feed status',None,None),
]

async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([GasSensor(entry.runtime_data,*item) for item in SENSORS])

class GasSensor(GasEntity,SensorEntity):
    def __init__(self,coordinator,key,name,device_class,unit):
        super().__init__(coordinator,key,name)
        self._attr_device_class = device_class
        self._attr_native_unit_of_measurement = unit
        self._attr_icon = 'mdi:clock-outline' if key.startswith('next_') else 'mdi:fire'
    @property
    def native_value(self):
        value = self.coordinator.data[self.key]
        if self.key == 'effective_date' and value:
            from datetime import date
            return date.fromisoformat(value)
        return value
    @property
    def extra_state_attributes(self):
        if self.key == 'source':
            d = self.coordinator.data
            return {'source_url':d['source_url'],'update_error':d['error'],'provider':self.coordinator.provider,'city':self.coordinator.settings['city'],'area':self.coordinator.settings.get('area',''),'scope':'provider-wide unless manual override','actual_supply_measured':False}
        return None
