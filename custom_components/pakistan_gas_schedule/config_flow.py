import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from .const import DOMAIN
from .schedule import PROVIDERS, parse_windows, https_url


def schema(data, options=False):
    fields = {}
    if not options:
        fields[vol.Required('provider', default=data.get('provider','sngpl'))] = vol.In(PROVIDERS)
        fields[vol.Required('city', default=data.get('city','Lahore'))] = str
        fields[vol.Optional('area', default=data.get('area',''))] = str
    fields[vol.Required('automatic', default=data.get('automatic',True))] = bool
    for key in ('feed_url', 'manual_windows'):
        fields[vol.Optional(key, description={'suggested_value': data.get(key, '')})] = str
    return vol.Schema(fields)


def errors(data):
    result = {}
    if 'city' in data and not data['city'].strip():
        result['city'] = 'required'
    if data.get('feed_url') and not https_url(data['feed_url']):
        result['feed_url'] = 'invalid_url'
    if data.get('manual_windows'):
        try:
            parse_windows(data['manual_windows'])
        except ValueError:
            result['manual_windows'] = 'invalid_windows'
    return result


class GasConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        err = {}
        if user_input is not None:
            # An empty optional field is omitted by the frontend. Explicit
            # blanks override values stored during initial configuration.
            user_input = {'feed_url': '', 'manual_windows': '', **user_input}
            err = errors(user_input)
            if not err:
                provider, city, area = (user_input[k].strip() for k in ('provider','city','area'))
                await self.async_set_unique_id(f'{provider}:{city.casefold()}:{area.casefold()}')
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=f'{PROVIDERS[provider]} {city}' + (f' – {area}' if area else ''), data=user_input)
        return self.async_show_form(step_id='user', data_schema=schema(user_input or {}), errors=err)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return GasOptionsFlow()


class GasOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        err = {}
        if user_input is not None:
            # An empty optional field is omitted by the frontend. Explicit
            # blanks override values stored during initial configuration.
            user_input = {'feed_url': '', 'manual_windows': '', **user_input}
            err = errors(user_input)
            if not err:
                return self.async_create_entry(title='', data=user_input)
        return self.async_show_form(step_id='init', data_schema=schema(user_input or {**self.config_entry.data, **self.config_entry.options}, True), errors=err)
