# Public Transit Vienna

Home Assistant departure boards for Austrian public transport, including Wiener Linien and regional buses such as 266. Uses the unofficial ÖBB Scotty interface; live coverage depends on the operator and is not guaranteed. No personal API key required.

## Install via HACS

Add `https://github.com/asacic/ha-public-transit-vienna` as a custom repository, category Integration. Download, restart Home Assistant, then add Public Transit Vienna under Settings > Devices & services. Search for Unterlaaer Straße (or any stop), select the matching result, and leave the line and destination filters blank to configure them per card. Default refresh: 90 seconds.

Edit your dashboard and add the Public Transit Vienna card. Select a configured stop and enter lines such as `70A, 266`. Add another integration entry for each additional stop.

The card is registered automatically in storage-mode dashboards where supported. If it does not appear, use Settings > Dashboards > Resources to add `/public_transit_vienna/public-transit-vienna-card.js?v=1.1.0` as a JavaScript module and reload the browser. No filesystem access is needed for this fallback.

Manual dashboard YAML:

```yaml
type: custom:public-transit-vienna-card
entity: sensor.example_next_departure
lines: ["70A", "266"]
count: 8
```

Replace the entity with your actual sensor. Scheduled departures are labeled separately from real-time departures. The line selector reflects the currently returned board; you can also enter a line manually. This does not guarantee that the provider returns that line.

## Status

Experimental release. Python and JavaScript syntax checked, not tested inside a running Home Assistant installation. Live 266 coverage at the requested stop is not verified. The unofficial Scotty interface may change. No route planner or retro cards are included.
