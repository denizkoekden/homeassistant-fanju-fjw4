"""The FanJu FJW4 weather station integration."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntry

from .const import DOMAIN, MODE_LOCAL
from .coordinator import FanjuConfigEntry, FanjuDataUpdateCoordinator

PLATFORMS: list[Platform] = [Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: FanjuConfigEntry) -> bool:
    """Set up FanJu FJW4 from a config entry."""
    coordinator = FanjuDataUpdateCoordinator(hass, entry)
    if coordinator.mode == MODE_LOCAL:
        await coordinator.async_start_local()
        entry.async_on_unload(coordinator.async_stop_local)
    else:
        await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: FanjuConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_config_entry_device(
    hass: HomeAssistant, entry: FanjuConfigEntry, device_entry: DeviceEntry
) -> bool:
    """Allow removing devices left over from an earlier identifier (e.g. cloud mode)."""
    coordinator = getattr(entry, "runtime_data", None)
    current = coordinator.device_identifier if coordinator else None
    return current is not None and (DOMAIN, current) not in device_entry.identifiers


async def _async_update_listener(hass: HomeAssistant, entry: FanjuConfigEntry) -> None:
    """Reload the entry when its options change (e.g. polling interval)."""
    await hass.config_entries.async_reload(entry.entry_id)
