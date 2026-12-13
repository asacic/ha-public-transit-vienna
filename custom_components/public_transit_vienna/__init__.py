from datetime import timedelta
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
import logging
from .api import Client, TransitError
from .card_registration import register_card

DOMAIN = 'public_transit_vienna'
_LOGGER = logging.getLogger(__name__)

async def async_setup_entry(hass, entry):
    await register_card(hass)
    client=Client(async_get_clientsession(hass))
    async def update():
        try:
            return await client.departures(entry.data['station'])
        except TransitError as exc:
            raise UpdateFailed(str(exc)) from exc
    coordinator=DataUpdateCoordinator(hass,_LOGGER,name=entry.title,update_method=update,update_interval=timedelta(seconds=entry.options.get('interval',entry.data.get('interval',90))))
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data=coordinator
    entry.async_on_unload(entry.add_update_listener(_reload))
    await hass.config_entries.async_forward_entry_setups(entry,['sensor'])
    return True

async def _reload(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)

async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry,['sensor'])
