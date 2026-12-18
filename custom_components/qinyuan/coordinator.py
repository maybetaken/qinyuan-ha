"""DataUpdateCoordinator for 沁园智联 (read-only)."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from . import const
from .api import QinyuanApi, QinyuanAuthError, QinyuanError

_LOGGER = logging.getLogger(__name__)


class QinyuanCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """轮询云端：设备列表(状态) + 物模型属性。"""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: QinyuanApi) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{const.DOMAIN}:{entry.data[const.CONF_DEVICE_NAME]}",
            update_interval=const.DEFAULT_SCAN_INTERVAL,
        )
        self.entry = entry
        self.api = api

    async def _login(self) -> None:
        try:
            await self.api.async_login(
                self.entry.data[const.CONF_ACCOUNT],
                self.entry.data[CONF_PASSWORD],
            )
        except QinyuanAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except QinyuanError as err:
            raise UpdateFailed(f"登录失败: {err}") from err

    async def _async_update_data(self) -> dict[str, Any]:
        device_id = self.entry.data[const.CONF_DEVICE_ID]
        if not self.api.token:
            await self._login()

        try:
            devices = await self.api.async_get_devices()
            props = await self.api.async_get_device_props(device_id)
        except QinyuanAuthError:
            # token 过期：重新登录后再试一次
            self.api.clear_token()
            await self._login()
            try:
                devices = await self.api.async_get_devices()
                props = await self.api.async_get_device_props(device_id)
            except QinyuanError as err:
                raise UpdateFailed(str(err)) from err
        except QinyuanError as err:
            raise UpdateFailed(str(err)) from err

        device = next(
            (d for d in devices if str(d.get("deviceId")) == device_id),
            None,
        )
        return {
            "device": device or {},
            "online": bool(device and device.get("status") in (1, "1", True)),
            "props": props,
        }
