"""Config flow for Auckland Council integration."""

from __future__ import annotations

import logging
import re
from typing import Any

import homeassistant.helpers.config_validation as cv
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector

from .const import (
    CONF_COLLECTION_TIME,
    CONF_PROPERTY_ID,
    CONF_SOCKS5_PASSWORD,
    CONF_SOCKS5_URL,
    CONF_SOCKS5_USERNAME,
    DEFAULT_COLLECTION_TIME,
    DEFAULT_NAME,
    DOMAIN,
    parse_socks5_url,
    validate_property_id,
)

_LOGGER = logging.getLogger(__name__)

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_PROPERTY_ID): cv.string,
        vol.Optional(CONF_COLLECTION_TIME, default=DEFAULT_COLLECTION_TIME): cv.string,
        vol.Optional(CONF_SOCKS5_URL, default=""): cv.string,
        vol.Optional(CONF_SOCKS5_USERNAME, default=""): cv.string,
        vol.Optional(CONF_SOCKS5_PASSWORD, default=""): selector.TextSelector(
            selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
        ),
    }
)


def _validate_proxy_settings(user_input: dict[str, Any]) -> dict[str, str]:
    """Normalize and validate SOCKS5 proxy settings."""
    for key in (CONF_SOCKS5_URL, CONF_SOCKS5_USERNAME):
        user_input[key] = user_input.get(key, "").strip()
    user_input[CONF_SOCKS5_PASSWORD] = user_input.get(CONF_SOCKS5_PASSWORD, "")

    socks5_url = user_input[CONF_SOCKS5_URL]
    username = user_input[CONF_SOCKS5_USERNAME]
    password = user_input[CONF_SOCKS5_PASSWORD]
    errors = {}
    if socks5_url:
        try:
            parse_socks5_url(socks5_url)
        except ValueError:
            errors[CONF_SOCKS5_URL] = "invalid_socks5_url"
    elif username or password:
        errors[CONF_SOCKS5_URL] = "socks5_url_required"
    if username and not password:
        errors[CONF_SOCKS5_PASSWORD] = "socks5_password_required"
    if password and not username:
        errors[CONF_SOCKS5_USERNAME] = "socks5_username_required"
    return errors


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Auckland Council."""

    VERSION = 2

    @staticmethod
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> config_entries.OptionsFlow:
        """Get the options flow for this handler."""
        return OptionsFlowHandler()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step."""
        if user_input is None:
            return self.async_show_form(
                step_id="user",
                data_schema=STEP_USER_DATA_SCHEMA,
                description_placeholders={},
            )

        errors = {}

        property_id = user_input[CONF_PROPERTY_ID]
        collection_time = user_input[CONF_COLLECTION_TIME]

        # Validate property ID is numeric and between 5-15 digits
        if not validate_property_id(property_id):
            errors[CONF_PROPERTY_ID] = "invalid_property_id"

        # Validate collection time format (HH:MM)
        if not re.match(r"^([0-1]?[0-9]|2[0-3]):[0-5][0-9]$", collection_time):
            errors[CONF_COLLECTION_TIME] = "invalid_time_format"

        errors.update(_validate_proxy_settings(user_input))

        if not errors:
            # Check if already configured
            await self.async_set_unique_id(property_id)
            self._abort_if_unique_id_configured()

            return self.async_create_entry(
                title=f"{DEFAULT_NAME} - {property_id}",
                data={
                    CONF_PROPERTY_ID: property_id,
                    CONF_COLLECTION_TIME: collection_time,
                    CONF_SOCKS5_URL: user_input[CONF_SOCKS5_URL],
                    CONF_SOCKS5_USERNAME: user_input[CONF_SOCKS5_USERNAME],
                    CONF_SOCKS5_PASSWORD: user_input[CONF_SOCKS5_PASSWORD],
                },
            )

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
            description_placeholders={},
        )


class CannotConnect(Exception):
    """Error to indicate we cannot connect."""


class InvalidPropertyId(Exception):
    """Error to indicate there is invalid property ID."""


class OptionsFlowHandler(config_entries.OptionsFlow):
    """Handle options flow for Auckland Council."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage the options."""
        if user_input is not None:
            errors = {}

            collection_time = user_input[CONF_COLLECTION_TIME]
            if not re.match(r"^([0-1]?[0-9]|2[0-3]):[0-5][0-9]$", collection_time):
                errors[CONF_COLLECTION_TIME] = "invalid_time_format"

            errors.update(_validate_proxy_settings(user_input))

            if not errors:
                return self.async_create_entry(title="", data=user_input)

            return self.async_show_form(
                step_id="init",
                data_schema=self._build_options_schema(),
                errors=errors,
            )

        return self.async_show_form(
            step_id="init",
            data_schema=self._build_options_schema(),
        )

    def _build_options_schema(self) -> vol.Schema:
        """Build the options schema with current values as defaults."""
        return vol.Schema(
            {
                vol.Optional(
                    CONF_COLLECTION_TIME,
                    default=self.config_entry.options.get(
                        CONF_COLLECTION_TIME,
                        self.config_entry.data.get(
                            CONF_COLLECTION_TIME, DEFAULT_COLLECTION_TIME
                        ),
                    ),
                ): cv.string,
                vol.Optional(
                    CONF_SOCKS5_URL,
                    default=self.config_entry.options.get(
                        CONF_SOCKS5_URL, self.config_entry.data.get(CONF_SOCKS5_URL, "")
                    ),
                ): cv.string,
                vol.Optional(
                    CONF_SOCKS5_USERNAME,
                    default=self.config_entry.options.get(
                        CONF_SOCKS5_USERNAME,
                        self.config_entry.data.get(CONF_SOCKS5_USERNAME, ""),
                    ),
                ): cv.string,
                vol.Optional(
                    CONF_SOCKS5_PASSWORD,
                    default=self.config_entry.options.get(
                        CONF_SOCKS5_PASSWORD,
                        self.config_entry.data.get(CONF_SOCKS5_PASSWORD, ""),
                    ),
                ): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                ),
            }
        )
