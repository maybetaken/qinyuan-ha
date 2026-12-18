"""沁园智联 (Qinyuan / Truliva) integration for Home Assistant.

只读集成：只拉取云端的 TDS / 滤芯寿命 / 水量 等状态，不向设备下发任何指令。
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from . import const
from .api import QinyuanApi
from .coordinator import QinyuanCoordinator

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.BINARY_SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up 沁园智联 from a config entry."""
    session = async_get_clientsession(hass)
    api = QinyuanApi(session)
    await api.async_login(entry.data[const.CONF_ACCOUNT], entry.data[CONF_PASSWORD])

    coordinator = QinyuanCoordinator(hass, entry, api)
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(const.DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[const.DOMAIN].pop(entry.entry_id, None)
    return unload_ok
