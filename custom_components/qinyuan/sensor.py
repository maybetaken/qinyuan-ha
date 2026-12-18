"""Sensors for 沁园智联 (read-only)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import const
from .coordinator import QinyuanCoordinator


def _prop(key: str) -> Callable[[dict[str, Any]], Any]:
    return lambda props: props.get(key)


@dataclass(frozen=True, kw_only=True)
class QinyuanSensorDescription(SensorEntityDescription):
    value_fn: Callable[[dict[str, Any]], Any] | None = None


SENSORS: tuple[QinyuanSensorDescription, ...] = (
    QinyuanSensorDescription(
        key="raw_tds",
        translation_key="raw_tds",
        icon="mdi:water-percent",
        native_unit_of_measurement="ppm",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_prop("RawWaterTDS"),
    ),
    QinyuanSensorDescription(
        key="pure_tds",
        translation_key="pure_tds",
        icon="mdi:water-opacity",
        native_unit_of_measurement="ppm",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_prop("FinishedWaterTDS"),
    ),
    QinyuanSensorDescription(
        key="in_temp",
        translation_key="in_temp",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_prop("in_temp"),
    ),
    QinyuanSensorDescription(
        key="pure_temp",
        translation_key="pure_temp",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_prop("pure_temp"),
    ),
    QinyuanSensorDescription(
        key="filter_1_life",
        translation_key="filter_1_life",
        icon="mdi:air-filter",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_prop("FilterLifeTimePercent_1"),
    ),
    QinyuanSensorDescription(
        key="filter_2_life",
        translation_key="filter_2_life",
        icon="mdi:air-filter",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_prop("FilterLifeTimePercent_2"),
    ),
    QinyuanSensorDescription(
        key="filter_1_work",
        translation_key="filter_1_work",
        icon="mdi:air-filter",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_prop("FilterWorkLifePercent_1"),
    ),
    QinyuanSensorDescription(
        key="filter_2_work",
        translation_key="filter_2_work",
        icon="mdi:air-filter",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_prop("FilterWorkLifePercent_2"),
    ),
    QinyuanSensorDescription(
        key="pure_water",
        translation_key="pure_water",
        icon="mdi:cup-water",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=_prop("PureWater"),
    ),
    QinyuanSensorDescription(
        key="hot_water",
        translation_key="hot_water",
        icon="mdi:cup",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=_prop("HotWater"),
    ),
    QinyuanSensorDescription(
        key="preheat_temp",
        translation_key="preheat_temp",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_prop("PreHeatTemp"),
    ),
    QinyuanSensorDescription(
        key="preheat_target",
        translation_key="preheat_target",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        value_fn=_prop("PreHeatTempSet"),
    ),
    QinyuanSensorDescription(
        key="work_state",
        translation_key="work_state",
        icon="mdi:state-machine",
        value_fn=_prop("WorkState"),
    ),
    QinyuanSensorDescription(
        key="firmware",
        translation_key="firmware",
        icon="mdi:chip",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_prop("FirmwareVersion"),
    ),
    QinyuanSensorDescription(
        key="wifi_rssi",
        translation_key="wifi_rssi",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement="dBm",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_prop("WiFI_RSSI"),
    ),
    QinyuanSensorDescription(
        key="report_time",
        translation_key="report_time",
        icon="mdi:clock-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_prop("reportTime"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: QinyuanCoordinator = hass.data[const.DOMAIN][entry.entry_id]
    async_add_entities(QinyuanSensor(coordinator, entry, desc) for desc in SENSORS)


def device_info(entry: ConfigEntry) -> dict[str, Any]:
    return {
        "identifiers": {(const.DOMAIN, entry.data[const.CONF_DEVICE_ID])},
        "name": entry.data[const.CONF_DEVICE_NAME],
        "manufacturer": const.MANUFACTURER,
        "model": entry.data.get(const.CONF_PRODUCT_MODEL) or const.DEFAULT_MODEL,
    }


class QinyuanSensor(CoordinatorEntity[QinyuanCoordinator], SensorEntity):
    """一台净水机上的一个只读传感器。"""

    _attr_has_entity_name = True
    entity_description: QinyuanSensorDescription

    def __init__(
        self,
        coordinator: QinyuanCoordinator,
        entry: ConfigEntry,
        description: QinyuanSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_device_info = device_info(entry)
        self._attr_unique_id = f"{entry.data[const.CONF_DEVICE_ID]}_{description.key}"

    @property
    def suggested_object_id(self) -> str | None:
        return f"qinyuan_{self.entity_description.key}"

    @property
    def native_value(self) -> Any:
        props = (self.coordinator.data or {}).get("props") or {}
        if self.entity_description.value_fn is None:
            return None
        return self.entity_description.value_fn(props)
