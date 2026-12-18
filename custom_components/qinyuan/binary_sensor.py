"""Binary sensors for 沁园智联 (read-only)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import const
from .coordinator import QinyuanCoordinator
from .sensor import device_info


def _flag(key: str) -> Callable[[dict[str, Any]], bool]:
    return lambda props: bool(props.get(key))


def _has_fault(props: dict[str, Any]) -> bool:
    return any(
        k.startswith("Error_") and str(v) not in ("0", "None", "")
        for k, v in props.items()
    )


@dataclass(frozen=True, kw_only=True)
class QinyuanBinaryDescription(BinarySensorEntityDescription):
    value_fn: Callable[[dict[str, Any]], bool] | None = None
    # True 时读 coordinator.data["online"]，否则读 props
    from_online: bool = False


BINARY_SENSORS: tuple[QinyuanBinaryDescription, ...] = (
    QinyuanBinaryDescription(
        key="online",
        translation_key="online",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        from_online=True,
    ),
    QinyuanBinaryDescription(
        key="washing",
        translation_key="washing",
        icon="mdi:water-sync",
        value_fn=_flag("WashingSwitch"),
    ),
    QinyuanBinaryDescription(
        key="child_lock",
        translation_key="child_lock",
        icon="mdi:lock",
        value_fn=_flag("ChildLockSwitch"),
    ),
    QinyuanBinaryDescription(
        key="preheat",
        translation_key="preheat",
        icon="mdi:fire",
        value_fn=_flag("PreHeatState"),
    ),
    QinyuanBinaryDescription(
        key="hot_tank",
        translation_key="hot_tank",
        icon="mdi:water-boiler",
        value_fn=_flag("HotTankSwitch"),
    ),
    QinyuanBinaryDescription(
        key="fault",
        translation_key="fault",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=_has_fault,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: QinyuanCoordinator = hass.data[const.DOMAIN][entry.entry_id]
    async_add_entities(
        QinyuanBinarySensor(coordinator, entry, d) for d in BINARY_SENSORS
    )


class QinyuanBinarySensor(CoordinatorEntity[QinyuanCoordinator], BinarySensorEntity):
    """净水机的开关量状态。"""

    _attr_has_entity_name = True
    entity_description: QinyuanBinaryDescription

    def __init__(
        self,
        coordinator: QinyuanCoordinator,
        entry: ConfigEntry,
        description: QinyuanBinaryDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_device_info = device_info(entry)
        self._attr_unique_id = f"{entry.data[const.CONF_DEVICE_ID]}_{description.key}"

    @property
    def suggested_object_id(self) -> str | None:
        return f"qinyuan_{self.entity_description.key}"

    @property
    def is_on(self) -> bool | None:
        data = self.coordinator.data or {}
        if self.entity_description.from_online:
            return bool(data.get("online"))
        if self.entity_description.value_fn is None:
            return None
        return self.entity_description.value_fn(data.get("props") or {})
