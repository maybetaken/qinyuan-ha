"""Config flow for 沁园智联."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_PASSWORD
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from . import const
from .api import QinyuanApi, QinyuanAuthError, QinyuanError

_LOGGER = logging.getLogger(__name__)


class QinyuanConfigFlow(config_entries.ConfigFlow, domain=const.DOMAIN):
    """手机号 + 密码登录，选择要接入的净水机。"""

    VERSION = 1

    def __init__(self) -> None:
        self._account: str | None = None
        self._password: str | None = None
        self._devices: list[dict[str, Any]] = []

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        errors: dict[str, str] = {}
        placeholders: dict[str, str] = {}

        if user_input is not None:
            api = QinyuanApi(async_get_clientsession(self.hass))
            try:
                await api.async_login(
                    user_input[const.CONF_ACCOUNT], user_input[CONF_PASSWORD]
                )
                self._devices = await api.async_get_devices()
            except QinyuanAuthError as err:
                errors["base"] = "invalid_auth"
                placeholders["message"] = str(err)
            except QinyuanError as err:
                _LOGGER.warning("沁园智联登录失败: %s", err)
                errors["base"] = "cannot_connect"
                placeholders["message"] = str(err)
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Unexpected error during login")
                errors["base"] = "unknown"
            else:
                if not self._devices:
                    errors["base"] = "no_devices"
                else:
                    self._account = user_input[const.CONF_ACCOUNT]
                    self._password = user_input[CONF_PASSWORD]
                    return await self.async_step_device()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(const.CONF_ACCOUNT): str,
                    vol.Required(CONF_PASSWORD): str,
                }
            ),
            errors=errors,
            description_placeholders=placeholders or None,
        )

    async def async_step_device(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        if user_input is not None:
            device = next(
                d for d in self._devices if str(d.get("deviceId")) == user_input["device"]
            )
            device_id = str(device.get("deviceId"))
            await self.async_set_unique_id(device_id)
            self._abort_if_unique_id_configured()
            name = (
                device.get("deviceNickName")
                or device.get("productName")
                or device.get("productModel")
                or device_id
            )
            return self.async_create_entry(
                title=name,
                data={
                    const.CONF_ACCOUNT: self._account,
                    CONF_PASSWORD: self._password,
                    const.CONF_DEVICE_ID: device_id,
                    const.CONF_DEVICE_NAME: name,
                    const.CONF_PRODUCT_MODEL: device.get("productModel") or "",
                    const.CONF_PRODUCT_KEY: device.get("productKey") or "",
                },
            )

        options = {
            str(d.get("deviceId")): (
                d.get("deviceNickName")
                or d.get("productName")
                or d.get("productModel")
                or str(d.get("deviceId"))
            )
            for d in self._devices
        }
        return self.async_show_form(
            step_id="device",
            data_schema=vol.Schema({vol.Required("device"): vol.In(options)}),
        )
