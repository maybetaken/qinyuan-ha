"""Read-only HTTP client for the 沁园智联 cloud API.

只发 GET / 登录请求，不包含任何向设备下发指令的接口。
"""

from __future__ import annotations

import hashlib
import logging
import re
from typing import Any

import aiohttp

from . import const

_LOGGER = logging.getLogger(__name__)


class QinyuanError(Exception):
    """Base error for 沁园智联 API."""


class QinyuanAuthError(QinyuanError):
    """账号密码错误 / token 失效。"""


class QinyuanApi:
    """Thin async wrapper around the vendor cloud API (read-only)."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session
        self._token: str | None = None

    @property
    def token(self) -> str | None:
        return self._token

    def clear_token(self) -> None:
        self._token = None

    def _headers(self, auth: bool = False) -> dict[str, str]:
        headers = {"User-Agent": const.USER_AGENT}
        if auth and self._token:
            headers["Authorization"] = self._token
        return headers

    async def _read_json(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, str] | None = None,
        form: dict[str, str] | None = None,
        auth: bool = True,
    ) -> dict[str, Any]:
        url = const.API_BASE + path
        async with self._session.request(
            method,
            url,
            params=params,
            data=form,
            headers=self._headers(auth),
            timeout=aiohttp.ClientTimeout(total=20),
        ) as resp:
            text = await resp.text()
            _LOGGER.debug("%s %s -> %s %s", method, path, resp.status, text[:400])
            if resp.status >= 400:
                raise QinyuanError(f"HTTP {resp.status}: {text[:160]}")
            try:
                body = await resp.json(content_type=None)
            except Exception as err:  # noqa: BLE001
                raise QinyuanError(f"响应不是 JSON: {text[:160]}") from err

        code = body.get("code")
        if code == const.CODE_TOKEN_EXPIRED:
            raise QinyuanAuthError(body.get("message") or "登录过期")
        if body.get("success") is False or (code not in (None, const.CODE_OK)):
            raise QinyuanError(body.get("message") or f"业务错误 code={code}")
        return body

    # ------------------------------------------------------------------ auth
    async def async_login(self, account: str, password: str) -> None:
        """手机号 + 密码登录，拿到 Authorization token。

        password 可以是明文密码，也可以直接填 32 位 MD5（大写/小写都行），
        方便把已算好的哈希填进配置条目里。
        """
        pwd = password.strip()
        if re.fullmatch(r"[0-9a-fA-F]{32}", pwd):
            password_md5 = pwd.upper()
        else:
            password_md5 = hashlib.md5(pwd.encode()).hexdigest().upper()
        body = await self._read_json(
            "POST",
            const.PATH_LOGIN,
            form={
                "phone": account,
                "password": password_md5,
                "appType": const.APP_TYPE,
                "appVersion": const.APP_VERSION,
                "accessKey": const.ACCESS_KEY,
            },
            auth=False,
        )
        token = (body.get("data") or {}).get("token")
        if not token:
            raise QinyuanAuthError("登录响应里没有 token")
        self._token = token

    # ------------------------------------------------------------------ reads
    async def async_get_devices(self) -> list[dict[str, Any]]:
        """账号下绑定的净水机列表。"""
        body = await self._read_json("GET", const.PATH_DEVICE_LIST)
        return body.get("data") or []

    async def async_get_device_props(self, device_id: str) -> dict[str, Any]:
        """设备的物模型属性（TDS、滤芯寿命、水量、温度……只读快照）。"""
        body = await self._read_json(
            "GET", const.PATH_DEVICE_PROPS, params={"deviceId": device_id}
        )
        return body.get("data") or {}
