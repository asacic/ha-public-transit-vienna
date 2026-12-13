"""Serve the bundled dashboard card and register it in storage-mode dashboards."""
from pathlib import Path
import logging
from homeassistant.components.http import StaticPathConfig

_LOGGER = logging.getLogger(__name__)
URL = '/public_transit_vienna/public-transit-vienna-card.js'
VERSIONED_URL = URL + '?v=1.1.0'

async def register_card(hass):
    domain_data = hass.data.setdefault('public_transit_vienna', {})
    if not domain_data.get('card_path_registered'):
        await hass.http.async_register_static_paths([
            StaticPathConfig(URL, str(Path(__file__).parent / 'www' / 'public-transit-vienna-card.js'), False)
        ])
        domain_data['card_path_registered'] = True
    try:
        lovelace = hass.data.get('lovelace')
        resources = getattr(lovelace, 'resources', None)
        if resources is None and isinstance(lovelace, dict):
            resources = lovelace.get('resources')
        if resources is None or not hasattr(resources, 'async_create_item'):
            _LOGGER.warning('Add dashboard resource manually: %s (module)', VERSIONED_URL)
            return
        if not resources.loaded:
            await resources.async_load()
        for item in resources.async_items():
            if item.get('url', '').split('?')[0] == URL:
                if item['url'] != VERSIONED_URL:
                    await resources.async_update_item(item['id'], {'url': VERSIONED_URL, 'res_type': 'module'})
                return
        await resources.async_create_item({'url': VERSIONED_URL, 'res_type': 'module'})
    except Exception:
        _LOGGER.warning('Automatic card registration failed; add dashboard resource %s manually', VERSIONED_URL, exc_info=True)
