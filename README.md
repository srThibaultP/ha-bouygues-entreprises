# Bouygues Telecom Entreprises for Home Assistant

*[Français](README.fr.md)*

Home Assistant custom integration that reads the consumption of a **Bouygues Telecom Entreprises** mobile line (business customer area, user view): data, calls, SMS and out of bundle charges for the current billing cycle.

It uses the same API as the official **Bouygues Telecom - Entreprises** app. The customer area refreshes its counters a few times a day; the integration reads them every hour.

## Requirements

- Home Assistant 2026.11 or later
- A login for the Bouygues Telecom Entreprises customer area (`espaceclient.bouyguestelecom-entreprises.fr`) with the **user** view of the line. Pro offers managed on `mon-compte.bouyguestelecom.fr` are not supported.

## Installation

### Marketplace (recommended)

1. Marketplace → ⋮ → **Custom repositories** → paste `https://github.com/srThibaultP/ha-bouygues-entreprises` → category **Integration**
2. Install **Bouygues Telecom Entreprises**
3. Restart Home Assistant

### Manual

Copy `custom_components/bouygues_entreprises` into the `custom_components` folder of your configuration, then restart Home Assistant.

## Configuration

Settings → Devices & services → **Add integration** → **Bouygues Telecom Entreprises**, then enter the login and password of the customer area. The password is kept in the config entry, so the integration can log in again when its session expires. If the password changes, Home Assistant asks for the new one.

## Entities

| Entity | Unit | Notes |
| --- | --- | --- |
| Data used | GiB (any data size unit) | Current cycle, resets at the start of each cycle |
| Calls | min | Current cycle |
| SMS sent | | Current cycle |
| Out of bundle | € | Current cycle |
| Out of bundle data / calls / SMS | € | Disabled by default |
| Cycle start, Cycle end, Next invoice | date | |
| Last update | date | When the customer area last refreshed the counters (diagnostic) |

The API reports only what was used: it does not give the allowance of the plan. To show a gauge, set its maximum to your allowance.

Counters use the `total` state class with the start of the cycle as `last_reset`, so long term statistics restart at each cycle.

## Diagnostics

Diagnostics include the raw answer of the customer area, with the login, password, phone number and contract numbers redacted.

## Disclaimer

This project is not affiliated with or endorsed by Bouygues Telecom. "Bouygues Telecom" and the brand icon (the icon of the official "Bouygues Telecom - Entreprises" app) are trademarks of their owner, used here only to identify the service the integration connects to. See [NOTICE](NOTICE).

## License

[Apache License 2.0](LICENSE)
