"""Exercise Home Assistant's config and options flows and real entity states."""
import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er

DOMAIN = "pakistan_gas_schedule"


@pytest.mark.parametrize("provider", ["sngpl", "ssgc"])
async def test_clear_options(hass, enable_custom_integrations, provider):
    manager = hass.config_entries
    flow = await manager.flow.async_init(DOMAIN, context={"source": "user"})
    initial = {"provider": provider, "city": "Lahore" if provider == "sngpl" else "Karachi",
               "automatic": False, "feed_url": "https://example.org/first",
               "manual_windows": "all"}
    result = await manager.flow.async_configure(flow["flow_id"], initial)
    assert result["type"] == FlowResultType.CREATE_ENTRY
    entry = result["result"]
    await hass.async_block_till_done()
    assert entry.state == ConfigEntryState.LOADED
    registry = er.async_get(hass)

    def state(key):
        entity = registry.async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_{key}")
        return hass.states.get(entity).state

    async def edit(**changes):
        form = await manager.options.async_init(entry.entry_id)
        for key in form["data_schema"].schema:
            if str(key) in ("feed_url", "manual_windows"):
                assert key.description["suggested_value"] == entry.options.get(str(key), entry.data[str(key)])
        result = await manager.options.async_configure(form["flow_id"], {"automatic": False, **changes})
        assert result["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()
        assert entry.state == ConfigEntryState.LOADED
        for key in ("manual_windows", "feed_url"):
            assert entry.options[key] == changes.get(key, "")
            assert entry.runtime_data.settings[key] == changes.get(key, "")

    assert state("schedule") == "all"
    await edit(feed_url="https://example.org/second", manual_windows="none")
    assert state("schedule") == "none"
    await edit(manual_windows="06:00-08:00")
    assert state("schedule") == "06:00-08:00"
    await edit(feed_url="https://example.org/third")
    assert state("source") == "bundled"
    await edit()
    assert await manager.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert state("source") == "bundled"
    assert float(state("hours")) == 8
    assert entry.runtime_data.settings["feed_url"] == ""
    assert entry.runtime_data.settings["manual_windows"] == ""
    assert await manager.async_unload(entry.entry_id)
