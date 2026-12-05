# Inkbird ISC-027BW for Home Assistant

Local control of an Inkbird ISC-027BW grill controller over Wi-Fi. Temperatures, fan output, grill setpoint, meat-probe targets, fan control, and a pit dashboard card. The integration talks to the controller on your LAN (Tuya protocol 3.4, TCP port 6668). It does not need Bluetooth or the Tuya cloud at runtime.

## Install

1. In HACS, open **Custom repositories** and add `https://github.com/samhstein/inkbird` as type **Integration**.
2. Install **Inkbird ISC-027BW** and restart Home Assistant.
3. Give the controller a DHCP reservation in your router so its IP address stays the same.

## Set up

Go to **Settings → Devices & services → Add integration → Inkbird ISC-027BW**.

- **Enter details manually:** the controller's IPv4 address, device ID, and Tuya local key. Get the device ID and local key by following the steps below.
- **Import from Tuya:** if the built-in Tuya integration already has the controller loaded, pick it from the list and enter its IPv4 address.

Keep the local key private. If the controller is re-paired, the key changes, and Home Assistant will ask for the new one.

### Get the device ID and local key

The controller has to be registered to a Tuya account. The [TinyTuya](https://github.com/jasonacox/tinytuya) wizard uses a free Tuya IoT Platform project to read the device ID and local key from that account.

1. Create a free account at [iot.tuya.com](https://iot.tuya.com) and create a Cloud project. Choose the data center that matches your region.
2. In the project, link the Tuya app account the controller is registered to. The project shows a QR code to scan in the Tuya Smart or Smart Life app.
3. Copy the project's **API key** (Access ID) and **API secret**.
4. Install TinyTuya and run the wizard:

   ```sh
   pip install tinytuya
   python3 -m tinytuya wizard
   ```

5. Enter the API key and secret. For the device ID, enter `scan` to find a device on your network, or enter any device ID from your Tuya account. Enter your region: `us`, `us-e`, `eu`, `eu-w`, `in`, `sg`, or `cn`.
6. The wizard lists your devices with their IDs and local keys, and saves them to `devices.json`. Copy the ID and local key for the ISC-027BW. Keep `devices.json` and the wizard's API secret private, and do not commit them to a repository.

The IPv4 address comes from your router. Use the controller's DHCP reservation so it does not change.

## Using the controller

The controller is usually unplugged. Press **Connect** after you plug it in. A session lasts until the controller drops off, and the integration does not retry in between.

Entities:

- Sensors: grill temperature, meat 1–3 temperatures, fan output, and the stored grill and alarm settings
- Numbers: grill setpoint and meat 1–3 targets
- Switch: automatic fan control
- Button: Connect

## Pit dashboard card

The card is registered automatically. Add it to a dashboard with:

```yaml
type: custom:inkbird-pit-card
title: Pit dashboard
```

The card shows:

- Grill temperature, setpoint, and alarm limits
- Meat 1–3 temperatures, alarms, and targets
- Fan output and automatic fan control
- A temperature and fan history chart for the last 12 hours

With more than one controller, set `device_id` to the Home Assistant device ID.

### Presets

Presets hold a grill setpoint and up to three meat targets for a cook. The integration stores them, so no helper entities are needed. The card ships with eight presets: brisket, pork butt, spare ribs, baby backs, bone-in thighs, whole chicken, tri-tip, and turkey.

- **Tap a preset** to set the grill setpoint and meat targets. A single temperature applies to every connected probe.
- **Press and hold a preset** to edit its name and temperatures.
- **Change a temperature** after picking a preset and the card offers to update that preset to the current temperatures.

Presets only change setpoints and probe targets, so the controller has to be connected.

## Limits

- Meat probe readings show as unavailable when a probe is unplugged.
- The chart may show a dip to zero while the controller is disconnected.

## License

MIT. See [LICENSE](LICENSE).
