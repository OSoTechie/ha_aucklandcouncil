"""The Auckland Council integration."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import (
    CONF_COLLECTION_TIME,
    CONF_PROPERTY_ID,
    CONF_SOCKS5_PASSWORD,
    CONF_SOCKS5_URL,
    CONF_SOCKS5_USERNAME,
    DEFAULT_COLLECTION_TIME,
    DOMAIN,
)
from .sensor import AucklandCouncilDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Auckland Council from a config entry."""
    _LOGGER.debug("Setting up Auckland Council integration")

    property_id = entry.data[CONF_PROPERTY_ID]
    collection_time = entry.options.get(
        CONF_COLLECTION_TIME,
        entry.data.get(CONF_COLLECTION_TIME, DEFAULT_COLLECTION_TIME),
    )
    socks5_url = entry.options.get(CONF_SOCKS5_URL, entry.data.get(CONF_SOCKS5_URL, ""))
    socks5_username = entry.options.get(
        CONF_SOCKS5_USERNAME, entry.data.get(CONF_SOCKS5_USERNAME, "")
    )
    socks5_password = entry.options.get(
        CONF_SOCKS5_PASSWORD, entry.data.get(CONF_SOCKS5_PASSWORD, "")
    )

    coordinator = AucklandCouncilDataUpdateCoordinator(
        hass,
        property_id,
        collection_time,
        socks5_url,
        socks5_username,
        socks5_password,
    )

    # Try to restore persisted data; only fetch from API if stale or missing
    if not await coordinator.async_load_stored_data():
        # No valid stored data — fetch fresh (raises ConfigEntryNotReady on failure)
        await coordinator.async_config_entry_first_refresh()
    else:
        _LOGGER.debug(
            "Using stored collection data for property %s, skipping startup fetch",
            property_id,
        )

    # Store coordinator for platforms to access
    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = coordinator

    # Reload integration when options change
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    # Set up platforms
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Remove obsolete custom-proxy settings from older entries."""
    if entry.version != 1:
        return False

    data = dict(entry.data)
    options = dict(entry.options)
    had_proxy = any(
        values.get(key)
        for values in (data, options)
        for key in ("proxy_url", "proxy_token")
    )
    for values in (data, options):
        values.pop("proxy_url", None)
        values.pop("proxy_token", None)
    if had_proxy:
        _LOGGER.warning(
            "The custom proxy is no longer supported; configure a SOCKS5 proxy "
            "in integration options, otherwise requests will connect directly"
        )
    hass.config_entries.async_update_entry(entry, data=data, options=options, version=2)
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Handle options update — reload the integration."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    _LOGGER.debug("Unloading Auckland Council integration")

    # Unload platforms
    if unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        hass.data[DOMAIN].pop(entry.entry_id)

    return unload_ok
