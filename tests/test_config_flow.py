"""Exercise configuration and options through Home Assistant's flow managers."""

from unittest.mock import AsyncMock, patch

import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers.translation import async_get_translations
from pytest_homeassistant.common import MockConfigEntry

from custom_components.aucklandcouncil.const import (
    CONF_COLLECTION_TIME,
    CONF_PROPERTY_ID,
    CONF_SOCKS5_PASSWORD,
    CONF_SOCKS5_URL,
    CONF_SOCKS5_USERNAME,
    DOMAIN,
)

from .const import PROPERTY_ID


@pytest.mark.parametrize(
    ("category", "step"), [("config", "user"), ("options", "init")]
)
async def test_socks5_proxy_guidance(
    hass: HomeAssistant, category: str, step: str
) -> None:
    translations = await async_get_translations(hass, "en", category, {DOMAIN})
    prefix = f"component.{DOMAIN}.{category}.step.{step}"
    assert translations[f"{prefix}.data.socks5_url"].startswith("SOCKS5 proxy URL")
    description = translations[f"{prefix}.description"]
    assert "Leave the proxy fields blank to connect directly" in description
    assert "only to this integration" in description


async def test_user_flow(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    with patch(
        "custom_components.aucklandcouncil.async_setup_entry",
        new=AsyncMock(return_value=True),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_PROPERTY_ID: PROPERTY_ID,
                CONF_COLLECTION_TIME: "07:00",
                CONF_SOCKS5_URL: " socks5://proxy.example:1080 ",
                CONF_SOCKS5_USERNAME: " user ",
                CONF_SOCKS5_PASSWORD: "password",
            },
        )
        await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].unique_id == PROPERTY_ID
    assert result["data"] == {
        CONF_PROPERTY_ID: PROPERTY_ID,
        CONF_COLLECTION_TIME: "07:00",
        CONF_SOCKS5_URL: "socks5://proxy.example:1080",
        CONF_SOCKS5_USERNAME: "user",
        CONF_SOCKS5_PASSWORD: "password",
    }


@pytest.mark.parametrize(
    ("overrides", "errors"),
    [
        ({CONF_PROPERTY_ID: "not-an-id"}, {CONF_PROPERTY_ID: "invalid_property_id"}),
        (
            {CONF_COLLECTION_TIME: "25:00"},
            {CONF_COLLECTION_TIME: "invalid_time_format"},
        ),
        (
            {CONF_SOCKS5_URL: "http://proxy.example:1080"},
            {CONF_SOCKS5_URL: "invalid_socks5_url"},
        ),
        (
            {CONF_SOCKS5_URL: "socks5://proxy.example"},
            {CONF_SOCKS5_URL: "invalid_socks5_url"},
        ),
        (
            {CONF_SOCKS5_URL: "socks5://user:pass@proxy.example:1080"},
            {CONF_SOCKS5_URL: "invalid_socks5_url"},
        ),
        (
            {CONF_SOCKS5_URL: "socks5://proxy.example:70000"},
            {CONF_SOCKS5_URL: "invalid_socks5_url"},
        ),
        (
            {CONF_SOCKS5_URL: "socks5://proxy.example:1080/path"},
            {CONF_SOCKS5_URL: "invalid_socks5_url"},
        ),
        (
            {CONF_SOCKS5_URL: "socks5://[invalid:1080"},
            {CONF_SOCKS5_URL: "invalid_socks5_url"},
        ),
        (
            {CONF_SOCKS5_USERNAME: "user", CONF_SOCKS5_PASSWORD: "pass"},
            {CONF_SOCKS5_URL: "socks5_url_required"},
        ),
        (
            {CONF_SOCKS5_URL: "socks5://proxy:1080", CONF_SOCKS5_USERNAME: "user"},
            {CONF_SOCKS5_PASSWORD: "socks5_password_required"},
        ),
        (
            {CONF_SOCKS5_URL: "socks5://proxy:1080", CONF_SOCKS5_PASSWORD: "pass"},
            {CONF_SOCKS5_USERNAME: "socks5_username_required"},
        ),
    ],
)
async def test_invalid_user_input(
    hass: HomeAssistant, overrides: dict[str, str], errors: dict[str, str]
) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_PROPERTY_ID: PROPERTY_ID, CONF_COLLECTION_TIME: "07:00", **overrides},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == errors


async def test_already_configured(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_PROPERTY_ID: PROPERTY_ID, CONF_COLLECTION_TIME: "07:00"},
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_options_flow(hass: HomeAssistant, config_entry: MockConfigEntry) -> None:
    result = await hass.config_entries.options.async_init(config_entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_COLLECTION_TIME: "08:30",
            CONF_SOCKS5_URL: " socks5://proxy.example:1080 ",
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert config_entry.options == {
        CONF_COLLECTION_TIME: "08:30",
        CONF_SOCKS5_URL: "socks5://proxy.example:1080",
        CONF_SOCKS5_USERNAME: "",
        CONF_SOCKS5_PASSWORD: "",
    }


@pytest.mark.parametrize(
    ("overrides", "errors"),
    [
        ({CONF_COLLECTION_TIME: "bad"}, {CONF_COLLECTION_TIME: "invalid_time_format"}),
        (
            {CONF_SOCKS5_URL: "socks5://proxy:0"},
            {CONF_SOCKS5_URL: "invalid_socks5_url"},
        ),
        (
            {CONF_SOCKS5_URL: "socks5://proxy:1080", CONF_SOCKS5_USERNAME: "user"},
            {CONF_SOCKS5_PASSWORD: "socks5_password_required"},
        ),
        (
            {CONF_SOCKS5_USERNAME: "user", CONF_SOCKS5_PASSWORD: "pass"},
            {CONF_SOCKS5_URL: "socks5_url_required"},
        ),
    ],
)
async def test_invalid_options(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    overrides: dict[str, str],
    errors: dict[str, str],
) -> None:
    result = await hass.config_entries.options.async_init(config_entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_COLLECTION_TIME: "07:00", **overrides}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == errors
    assert not config_entry.options
