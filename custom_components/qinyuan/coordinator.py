"""DataUpdateCoordinator for 沁园智联 (read-only)."""

from __future__ import annotations

from datetime import timedelta
import logging
import random
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from . import const
from .api import QinyuanApi, QinyuanAuthError, QinyuanError

_LOGGER = logging.getLogger(__name__)


class QinyuanCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """轮询云端：设备列表(状态) + 物模型属性。

    注意：沁园后端是**单会话**（同一账号只保留最近一次登录的 token，
    重新登录会让旧 token 立即失效并提示「账号已在其他设备登录」）。
    所以这里不做自动重新登录：一旦 token 被 App 挤掉，就把实体挂成不可用并停手，
    避免和手机 App 互相踢；需要恢复时在 HA 里「重新加载」这个集成即可
    （重新加载会重新登录一次，会顶掉 App 当前的会话）。
    """

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: QinyuanApi) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{const.DOMAIN}:{entry.data[const.CONF_DEVICE_NAME]}",
            update_interval=const.DEFAULT_SCAN_INTERVAL,
        )
        self.entry = entry
        self.api = api

    async def _async_update_data(self) -> dict[str, Any]:
        device_id = self.entry.data[const.CONF_DEVICE_ID]

        if not self.api.token:
            raise UpdateFailed(
                "会话被其他设备占用或尚未登录：在 HA 里重新加载本集成可重新登录"
            )

        try:
            devices = await self.api.async_get_devices()
            props = await self.api.async_get_device_props(device_id)
        except QinyuanAuthError as err:
            # 不再自动重登，避免和 App 互相踢；保持静默，等待用户重新加载
            self.api.clear_token()
            _LOGGER.info("沁园会话被占用，暂停轮询: %s", err)
            raise UpdateFailed(f"会话被其他设备占用（{err}），已暂停轮询") from err
        except QinyuanError as err:
            raise UpdateFailed(str(err)) from err

        # 下一次轮询加上随机抖动（240~360 秒），避免机械固定间隔
        self.update_interval = timedelta(seconds=random.randint(240, 360))

        device = next(
            (d for d in devices if str(d.get("deviceId")) == device_id),
            None,
        )
        return {
            "device": device or {},
            "online": bool(device and device.get("status") in (1, "1", True)),
            "props": props,
        }
