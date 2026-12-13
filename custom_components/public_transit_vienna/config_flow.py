import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers import selector
from .api import Client, TransitError
from . import DOMAIN

def settings(data):
    return vol.Schema({vol.Optional('lines',default=data.get('lines','')):str,vol.Optional('direction',default=data.get('direction','')):str,vol.Required('interval',default=data.get('interval',90)):vol.All(vol.Coerce(int),vol.Range(min=60,max=600))})

class TransitFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION=1
    async def async_step_user(self,user_input=None):
        errors={}
        if user_input is not None:
            try:
                self.stations=await Client(async_get_clientsession(self.hass)).search(user_input['query'])
                if self.stations: return await self.async_step_stop()
                errors['base']='no_stops'
            except TransitError: errors['base']='cannot_connect'
        return self.async_show_form(step_id='user',data_schema=vol.Schema({vol.Required('query',default='Unterlaaer Straße'):str}),errors=errors)
    async def async_step_stop(self,user_input=None):
        if user_input is not None:
            self.station=next(s for s in self.stations if s['extId']==user_input['stop'])
            await self.async_set_unique_id(self.station['extId'])
            self._abort_if_unique_id_configured()
            return await self.async_step_filters()
        choices={s['extId']:f"{s['name']} ({s['extId']})" for s in self.stations}
        return self.async_show_form(step_id='stop',data_schema=vol.Schema({vol.Required('stop'):vol.In(choices)}))
    async def async_step_filters(self,user_input=None):
        if user_input is not None:
            return self.async_create_entry(title=self.station['name'],data={'station':self.station,**user_input})
        return self.async_show_form(step_id='filters',data_schema=settings({}))
    @staticmethod
    def async_get_options_flow(config_entry):
        return TransitOptions()

class TransitOptions(config_entries.OptionsFlow):
    async def async_step_init(self,user_input=None):
        if user_input is not None: return self.async_create_entry(title='',data=user_input)
        return self.async_show_form(step_id='init',data_schema=settings({**self.config_entry.data,**self.config_entry.options}))
