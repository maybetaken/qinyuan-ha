# 沁园智联 (Qinyuan / Truliva) for Home Assistant

把沁园（TRULIVA）智能净水机（如 **UR-D71297H**）接入 Home Assistant 的**只读**集成。

> **只读**：集成只调用登录、设备列表、物模型属性（`device/tsl/prop`）三个只读接口，
> 不会向设备下发任何控制指令（没有冲洗按钮、没有开关实体）。

## 设备探测结论

| 项 | 结果 |
|---|---|
| 局域网 | 主机名 `TRULIVA`，无任何开放端口（该机型只能走云端） |
| 局域网端口 | 1–65535 TCP 全部拒绝，无 UDP/mDNS 服务 → **没有本地接口** |
| 云端 API | `https://iot2.qinyuan.cn/web/api/app/*`（App：沁园智联 `com.bugull.qinyuan`） |

## 协议摘要（抓包 + 内存扫描得到）

1. **登录** `POST /web/api/app/user/login`，`application/x-www-form-urlencoded`
   ```
   phone=<手机号>
   password=<MD5(密码) 大写>
   appType=1
   appVersion=6006
   accessKey=1SNc3DS4W65fYLBI03SokWOSwUHcfjV4
   ```
   返回 `{"data":{"authCode":"...","token":"<32位HEX>"},"success":true}`；失败形如
   `{"code":104,"message":"手机号未注册"}`。
2. **鉴权**：之后所有请求带 `Authorization: <token>`（没有 `Bearer ` 前缀）。
   返回码：`100` 成功，`102` 登录过期（集成会自动重新登录）。
3. **设备列表** `GET /web/api/app/device/list` → 含 `deviceId`、`deviceNickName`、`productModel`、
   `productKey`、`status`（1=在线）等。
4. **实时数据** `GET /web/api/app/device/tsl/prop?deviceId=<deviceId>` → 返回 81 个物模型属性，
   例如 `RawWaterTDS`、`FinishedWaterTDS`、`in_temp`、`pure_temp`、`FilterLifeTimePercent_1/2`、
   `FilterWorkLifePercent_1/2`、`PureWater`、`HotWater`、`PreHeatTemp`、`PreHeatTempSet`、
   `WorkState`、`WashingSwitch`、`ChildLockSwitch`、`PreHeatState`、`HotTankSwitch`、`Error_*`、
   `WiFI_RSSI`、`FirmwareVersion`、`reportTime` 等。

## 实体

- **sensor**：原水 TDS、纯水 TDS、进水温度、纯水温度、滤芯1/2 寿命(%)、滤芯1/2 工作寿命(%)、
  累计纯水量、累计热水量、预热温度、预热设定温度、工作状态、固件版本（诊断）、WiFi 信号（诊断）、最近上报（诊断）
- **binary_sensor**：在线、冲洗中、童锁、预热中、热罐、故障

> `PureWater` / `HotWater` 云端返回的是原始整数（例如 `95707`、`298`），单位未在接口中说明，所以没有设单位。
> `WorkState` 也是原始值（待确认枚举含义）。

## 安装

把 `custom_components/qinyuan` 拷到 HA 的 `/config/custom_components/qinyuan`，重启 Home Assistant，
然后「设置 → 设备与服务 → 添加集成 → 搜 沁园智联」→ 输入**沁园智联 App 的手机号和密码** → 选择净水机。
轮询间隔 5 分钟（240~360 秒随机抖动）；token 被 App 挤掉后不自动重登。

## 目录结构

```
qinyuan-ha/
├── hacs.json
├── README.md
└── custom_components/qinyuan/
    ├── manifest.json
    ├── const.py            # API 常量（域名 / 路径 / accessKey）
    ├── api.py              # 只读客户端：登录 / 设备列表 / 物模型属性
    ├── coordinator.py      # 60s 轮询，102 自动重登
    ├── config_flow.py      # 手机号+密码 → 选设备
    ├── __init__.py
    ├── sensor.py           # 16 个传感器（props 字段映射）
    ├── binary_sensor.py    # 6 个开关量
    ├── strings.json
    └── translations/zh-Hans.json
```

## 注意：与手机 App 是单会话（会互相顶号）

实测沁园后端**同一账号只保留最近一次登录的 token**：新登录会让旧 token 立即失效，
接口返回 `code=102 账号已在其他设备登录，请重新登录`。
所以：

- App 重新登录后，HA 集成里的 token 会失效 → 本集成**不会自动重新登录**，而是把实体置为不可用并停止请求（不打扰 App）；
- 想让 HA 重新接管会话：在 HA「设置 → 设备与服务 → 沁园智联」里点「重新加载」（会重新登录一次，App 那边会被顶下线）；
- 相让两边**同时在线**：在沁园智联 App「我的 → 共享管理」把设备共享给另一个账号（家人手机号注册一个），
  HA 集成用那个被共享的账号登录，各自独立会话，互不影响。

## 不是“隐身”：关于服务端可观测性

本集成只是把你手动点 App 会发的 HTTP 请求变成低频只读轮询，请求头/参数与 App 一致（`User-Agent: okhttp/3.12.8`、`appVersion=6006`、`accessKey` 同 App 内置），但**不保证服务端不可察觉**：
登录 IP、token 使用时长、接口调用间隔（5 分钟 + 随机抖动）在服务端都是可见的，且与 App 的 MQTT 长连接不同。
如需把风险与主力账号隔离，请用「共享管理」把设备共享给另一个账号，HA 用那个账号登录。
