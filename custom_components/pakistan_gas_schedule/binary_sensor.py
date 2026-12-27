from homeassistant.components.binary_sensor import BinarySensorEntity, BinarySensorDeviceClass
from .entity import GasEntity

async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([GasBinary(entry.runtime_data,'active','Scheduled gas supply'),GasBinary(entry.runtime_data,'review','Schedule review required',BinarySensorDeviceClass.PROBLEM),GasBinary(entry.runtime_data,'error','Online update problem',BinarySensorDeviceClass.PROBLEM)])

class GasBinary(GasEntity,BinarySensorEntity):
    def __init__(self,coordinator,key,name,device_class=None):
        super().__init__(coordinator,key,name)
        self._attr_device_class = device_class
        self._attr_icon = 'mdi:fire' if key=='active' else 'mdi:alert-circle-outline'
    @property
    def is_on(self):
        return bool(self.coordinator.data[self.key])
