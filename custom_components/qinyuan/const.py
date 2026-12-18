"""Constants for the 沁园智联 (Qinyuan / Truliva) integration."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "qinyuan"
MANUFACTURER = "浙江沁园水处理科技有限公司"
DEFAULT_MODEL = "智能净水机"

CONF_ACCOUNT = "account"
CONF_PASSWORD = "password"
CONF_DEVICE_ID = "device_id"
CONF_DEVICE_NAME = "device_name"
CONF_PRODUCT_MODEL = "product_model"
CONF_PRODUCT_KEY = "product_key"

DEFAULT_SCAN_INTERVAL = timedelta(seconds=300)  # 5 分钟，且每次带 ±20% 随机抖动

# --- 抓包（mitmproxy + 模拟器）确认的云端协议 ---------------------------------
API_BASE = "https://iot2.qinyuan.cn"

# 厂商 App 内置的客户端标识
ACCESS_KEY = "1SNc3DS4W65fYLBI03SokWOSwUHcfjV4"
APP_TYPE = "1"
APP_VERSION = "6006"
USER_AGENT = "okhttp/3.12.8"

PATH_LOGIN = "/web/api/app/user/login"
PATH_DEVICE_LIST = "/web/api/app/device/list"
PATH_DEVICE_PROPS = "/web/api/app/device/tsl/prop"  # 物模型属性（只读）

# 业务返回码
CODE_OK = 100
CODE_TOKEN_EXPIRED = 102

# 集成只读取数据，不提供任何控制/写入能力。
