from datetime import datetime, timezone
from homeassistant.components.sensor import SensorEntity, SensorDeviceClass
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.device_registry import DeviceInfo
from .api import filter_rows
from . import DOMAIN

async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([Departures(entry)])

class Departures(CoordinatorEntity,SensorEntity):
    _attr_has_entity_name=True
    _attr_name='Next departure'
    _attr_device_class=SensorDeviceClass.TIMESTAMP
    _attr_icon='mdi:bus-clock'
    def __init__(self,entry):
        super().__init__(entry.runtime_data)
        self.entry=entry
        self._attr_unique_id=entry.entry_id+'_departures'
        self._attr_device_info=DeviceInfo(identifiers={(DOMAIN,entry.entry_id)},name=entry.title,manufacturer='Public Transit Vienna')
    @property
    def rows(self):
        settings={**self.entry.data,**self.entry.options}
        return filter_rows(self.coordinator.data or [],settings.get('lines',''),settings.get('direction',''))
    @property
    def native_value(self):
        return next((datetime.fromisoformat(r['time']) for r in self.rows if not r['cancelled'] and datetime.fromisoformat(r['time'])>=datetime.now(timezone.utc)),None)
    @property
    def extra_state_attributes(self):
        return {'stop_name':self.entry.title,'departures':self.rows,'available_lines':sorted({r['line'] for r in self.coordinator.data or []}),'attribution':'Timetable information: ÖBB Scotty (unofficial interface)'}
