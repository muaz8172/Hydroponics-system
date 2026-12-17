# Turn off the pumps (motors)

The ESP32 controls three pump relays. You turn them off by sending a short text
command to the MQTT topic `hydro/cmd`. The bridge (`backend/bridge.py`) passes it
on to the ESP32 over USB. Commands are not case-sensitive.

| Dashboard name | Firmware name | Relay pin | OFF command | ON command |
|---|---|---|---|---|
| Sampling In  | Pump A (Pump In)        | GPIO18 | `pumpaoff`  | `pumpaon`  |
| Sampling Out | Pump B (Pump Out)       | GPIO19 | `pumpboff`  | `pumpbon`  |
| Nutrient     | Sampling pump (Pump N)  | GPIO21 | `sampleoff` | `sampleon` |

## Turn off every pump

Run this on the Pi:

```bash
mosquitto_pub -h localhost -t hydro/cmd -m pumpaoff
mosquitto_pub -h localhost -t hydro/cmd -m pumpboff
mosquitto_pub -h localhost -t hydro/cmd -m sampleoff
```

From another computer on the same network, put the Pi's IP address in place of `localhost`.

## Turn off one pump

```bash
mosquitto_pub -h localhost -t hydro/cmd -m pumpaoff    # Sampling In
mosquitto_pub -h localhost -t hydro/cmd -m pumpboff    # Sampling Out
mosquitto_pub -h localhost -t hydro/cmd -m sampleoff   # Nutrient
```

## From the dashboard

Open the **Calibration** tab. Type the command (for example `pumpaoff`) in the
command box and send it. The ESP32's reply shows in the log below the box.

## Check that it worked

```bash
mosquitto_sub -h localhost -t hydro/log -C 3 &   # wait for the reply
mosquitto_pub -h localhost -t hydro/cmd -m status
```

The status reply has a line like `# Pump MANUAL  A=OFF B=OFF` and `# Sampling pump OFF`.
The pump cards on the dashboard also change to OFF.

## Turn them back on

| What | Command |
|---|---|
| Sampling In + Sampling Out back to automatic EC/pH control | `pumpauto` |
| Nutrient pump back on | `sampleon` |

## Things to know

- **Manual mode.** `pumpaoff` / `pumpboff` switch Sampling In and Sampling Out to
  MANUAL mode, so the automatic EC/pH control stops turning them on. They stay off
  until you send `pumpauto` (or `pumpaon` / `pumpbon`).
- **The Nutrient pump stays off** after `sampleoff` until you send `sampleon`.
- **A reboot turns them back on.** When the ESP32 restarts (Pi reboot, bridge restart,
  USB replug or EN button), the firmware goes back to AUTO mode with the Nutrient pump
  enabled. After the start delay (30 s Nutrient, 60 s Sampling In/Out) the pumps can
  run again. Send the OFF commands again after a restart if you need them to stay off.
- **Tank low turns everything off by itself.** When the tank level is low, the firmware
  turns all pumps off and blocks the ON commands until the tank is refilled.
- **If the bridge is not running**, the commands go nowhere. Check it with
  `systemctl status hydro-bridge`. In an emergency, unplug the pump power supply.
