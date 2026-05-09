# ReadGpsTrack

Parse a GPX file and display all waypoints, routes, and tracks interactively in Google Maps via a temporary HTML file opened in your browser.

## Features

- Displays waypoints, routes, and tracks from any GPX 1.1 file
- Interactive sidebar with checkboxes to show/hide individual items
- Click a waypoint marker to see its name, description, elevation, and coordinates
- Click a route or track polyline to see its name and point count
- Click a sidebar label to pan and zoom the map to that item
- Color-coded routes and tracks for easy identification
- Automatically fits the map to all data on load
- If a waypoint named `MCenter` is present, the map zooms to it at startup

## Requirements

- Python 3.9+
- A Google Maps API key (optional — map loads without tiles if omitted)

No third-party Python packages are required.

## Usage

```bash
python read_and_display_gpx.py [gpx_file]
```

If no file is specified, defaults to `SaucyGpsTracks.gpx` in the current directory.

### Google Maps API Key

Set the `GOOGLE_MAPS_API_KEY` environment variable before running to enable full map tiles:

**Windows:**
```cmd
set GOOGLE_MAPS_API_KEY=your_key_here
python read_and_display_gpx.py
```

**Linux / macOS:**
```bash
export GOOGLE_MAPS_API_KEY=your_key_here
python read_and_display_gpx.py
```

## GPX File Format

Standard GPX 1.1 files are supported. The viewer reads:

- `<wpt>` — waypoints (name, description, elevation, timestamp)
- `<rte>` / `<rtept>` — routes
- `<trk>` / `<trkseg>` / `<trkpt>` — tracks with multiple segments

## MCenter Waypoint

If the GPX file contains a waypoint named exactly `MCenter`, the map will automatically center and zoom to that location on startup instead of fitting all data into view.
