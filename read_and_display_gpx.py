"""
read_and_display_gpx.py — Parse a GPX file and display all waypoints,
routes, and tracks in Google Maps via a temporary HTML file.

Usage:
    python read_and_display_gpx.py [gpx_file]
"""

import os
import sys
import webbrowser
import tempfile
import xml.etree.ElementTree as ET

GPX_NS = "http://www.topografix.com/GPX/1/1"
NS = {"g": GPX_NS}

DEFAULT_FILE = r".\SaucyGpsTracks.gpx"
# C:\Users\edmun\Projects\ReadGpsTrack

TRACK_COLORS = [
    "#e63946", "#2a9d8f", "#e9c46a", "#f4a261", "#264653",
    "#6a4c93", "#1982c4", "#8ac926", "#ff595e", "#ffca3a",
]
ROUTE_COLORS = [
    "#e8341a", "#34e81a", "#e8e01a", "#e81ae8", "#1ae8e8", "#1a73e8",
]


def _text(el, tag):
    child = el.find(tag, NS)
    return child.text if child is not None and child.text else ""


def _js_str(s):
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")


def parse_gpx(filename):
    tree = ET.parse(filename)
    root = tree.getroot()

    waypoints = []
    for wpt in root.findall("g:wpt", NS):
        lat = float(wpt.get("lat", "0"))
        lon = float(wpt.get("lon", "0"))
        name = _text(wpt, "g:name") or "Unnamed"
        desc = _text(wpt, "g:desc")
        ele_text = _text(wpt, "g:ele")
        ele = f"{float(ele_text):.1f} m" if ele_text else ""
        time = _text(wpt, "g:time")
        waypoints.append({"lat": lat, "lon": lon, "name": name,
                          "desc": desc, "ele": ele, "time": time})

    routes = []
    for rte in root.findall("g:rte", NS):
        name = _text(rte, "g:name") or "Unnamed Route"
        pts = []
        for rtept in rte.findall("g:rtept", NS):
            pts.append((float(rtept.get("lat", "0")), float(rtept.get("lon", "0"))))
        if pts:
            routes.append({"name": name, "pts": pts})

    tracks = []
    for trk in root.findall("g:trk", NS):
        name = _text(trk, "g:name") or "Unnamed Track"
        segs = []
        for seg in trk.findall("g:trkseg", NS):
            pts = [(float(p.get("lat", "0")), float(p.get("lon", "0")))
                   for p in seg.findall("g:trkpt", NS)]
            if pts:
                segs.append(pts)
        if segs:
            tracks.append({"name": name, "segs": segs,
                           "total_pts": sum(len(s) for s in segs)})

    return waypoints, routes, tracks


def build_html(waypoints, routes, tracks):
    api_key = os.environ.get("GOOGLE_MAPS_API_KEY", "")

    # Compute map center from all points
    all_lats, all_lons = [], []
    for w in waypoints:
        all_lats.append(w["lat"]); all_lons.append(w["lon"])
    for r in routes:
        for lat, lon in r["pts"]:
            all_lats.append(lat); all_lons.append(lon)
    for t in tracks:
        for seg in t["segs"]:
            for lat, lon in seg:
                all_lats.append(lat); all_lons.append(lon)

    center_lat = sum(all_lats) / len(all_lats) if all_lats else 0.0
    center_lon = sum(all_lons) / len(all_lons) if all_lons else 0.0

    # Build JS data arrays
    wpt_js_items = []
    for w in waypoints:
        parts = []
        if w["desc"]:
            parts.append(w["desc"])
        if w["ele"]:
            parts.append(f"Ele: {w['ele']}")
        if w["time"]:
            parts.append(w["time"][:10])
        info = " | ".join(parts)
        wpt_js_items.append(
            f'{{lat:{w["lat"]},lng:{w["lon"]},'
            f'name:"{_js_str(w["name"])}",info:"{_js_str(info)}"}}'
        )
    wpt_array = ",\n        ".join(wpt_js_items)

    rte_js_items = []
    for i, r in enumerate(routes):
        color = ROUTE_COLORS[i % len(ROUTE_COLORS)]
        pts_js = ",".join(f"{{lat:{lat},lng:{lon}}}" for lat, lon in r["pts"])
        rte_js_items.append(
            f'{{name:"{_js_str(r["name"])}",color:"{color}",pts:[{pts_js}]}}'
        )
    rte_array = ",\n        ".join(rte_js_items)

    trk_js_items = []
    for i, t in enumerate(tracks):
        color = TRACK_COLORS[i % len(TRACK_COLORS)]
        segs_js = ",".join(
            "[" + ",".join(f"{{lat:{lat},lng:{lon}}}" for lat, lon in seg) + "]"
            for seg in t["segs"]
        )
        trk_js_items.append(
            f'{{name:"{_js_str(t["name"])}",color:"{color}",'
            f'totalPts:{t["total_pts"]},segs:[{segs_js}]}}'
        )
    trk_array = ",\n        ".join(trk_js_items)

    return f'''<!DOCTYPE html>
<html>
<head>
    <title>GPX Viewer</title>
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{ font-family: Arial, sans-serif; display: flex; height: 100vh; overflow: hidden; }}
        #sidebar {{
            width: 270px; background: #1e1e2e; color: #cdd6f4;
            display: flex; flex-direction: column; overflow: hidden;
            border-right: 2px solid #313244; flex-shrink: 0;
        }}
        #sidebar-title {{
            font-size: 12px; padding: 10px 12px; background: #181825;
            color: #cba6f7; letter-spacing: 1px; text-transform: uppercase;
            border-bottom: 1px solid #313244; font-weight: bold;
        }}
        #sidebar-inner {{ overflow-y: auto; flex: 1; }}
        .section-hdr {{
            font-size: 11px; font-weight: bold; color: #a6adc8; padding: 7px 12px 4px;
            text-transform: uppercase; letter-spacing: 0.5px; cursor: pointer;
            user-select: none; border-top: 1px solid #313244;
            display: flex; justify-content: space-between; align-items: center;
        }}
        .section-hdr:hover {{ background: #27273a; }}
        .badge {{
            background: #313244; border-radius: 10px;
            padding: 1px 7px; font-size: 10px; color: #cdd6f4;
        }}
        .item {{
            display: flex; align-items: center; padding: 3px 10px 3px 14px;
            font-size: 12px; gap: 6px;
        }}
        .item:hover {{ background: #27273a; }}
        .item input[type=checkbox] {{ accent-color: #cba6f7; cursor: pointer; flex-shrink: 0; }}
        .swatch {{ width: 11px; height: 11px; border-radius: 2px; flex-shrink: 0; }}
        .item label {{
            cursor: pointer; overflow: hidden; text-overflow: ellipsis;
            white-space: nowrap; flex: 1;
        }}
        .pts {{ color: #6c7086; font-size: 10px; flex-shrink: 0; }}
        #map {{ flex: 1; }}
    </style>
</head>
<body>
<div id="sidebar">
    <div id="sidebar-title">GPX Viewer</div>
    <div id="sidebar-inner">
        <div class="section-hdr" onclick="toggleSection('wpt-list')">
            Waypoints <span class="badge">{len(waypoints)}</span>
        </div>
        <div id="wpt-list"></div>

        <div class="section-hdr" onclick="toggleSection('rte-list')">
            Routes <span class="badge">{len(routes)}</span>
        </div>
        <div id="rte-list"></div>

        <div class="section-hdr" onclick="toggleSection('trk-list')">
            Tracks <span class="badge">{len(tracks)}</span>
        </div>
        <div id="trk-list"></div>
    </div>
</div>
<div id="map"></div>

<script>
    const waypointData = [
        {wpt_array}
    ];
    const routeData = [
        {rte_array}
    ];
    const trackData = [
        {trk_array}
    ];

    let map, infoWindow;

    function toggleSection(id) {{
        const el = document.getElementById(id);
        el.style.display = el.style.display === 'none' ? '' : 'none';
    }}

    function initMap() {{
        map = new google.maps.Map(document.getElementById('map'), {{
            zoom: 10,
            center: {{ lat: {center_lat:.5f}, lng: {center_lon:.5f} }},
            mapTypeId: 'satellite',
        }});
        infoWindow = new google.maps.InfoWindow();
        const bounds = new google.maps.LatLngBounds();

        // --- Waypoints ---
        const wptList = document.getElementById('wpt-list');
        waypointData.forEach((w, i) => {{
            const pos = {{ lat: w.lat, lng: w.lng }};
            bounds.extend(pos);
            const marker = new google.maps.Marker({{
                position: pos, map,
                title: w.name,
                label: {{ text: String(i + 1), fontSize: '10px', color: '#333' }},
                icon: {{
                    path: google.maps.SymbolPath.CIRCLE,
                    scale: 9,
                    fillColor: '#f5c518', fillOpacity: 0.95,
                    strokeColor: '#7a5800', strokeWeight: 1.5,
                }},
            }});
            marker.addListener('click', () => {{
                infoWindow.setContent(
                    '<strong>' + w.name + '</strong>' +
                    (w.info ? '<br><small>' + w.info + '</small>' : '') +
                    '<br>Lat: ' + w.lat.toFixed(5) + '&nbsp; Lon: ' + w.lng.toFixed(5)
                );
                infoWindow.open(map, marker);
            }});

            const row = document.createElement('div');
            row.className = 'item';
            const cb = document.createElement('input');
            cb.type = 'checkbox'; cb.checked = true;
            cb.onchange = () => marker.setMap(cb.checked ? map : null);
            const sw = document.createElement('div');
            sw.className = 'swatch'; sw.style.background = '#f5c518';
            const lbl = document.createElement('label');
            lbl.title = w.name + (w.info ? ' — ' + w.info : '');
            lbl.textContent = w.name;
            lbl.onclick = () => {{ map.panTo(pos); map.setZoom(14); }};
            row.append(cb, sw, lbl);
            wptList.appendChild(row);
        }});

        // --- Routes ---
        const rteList = document.getElementById('rte-list');
        routeData.forEach(r => {{
            r.pts.forEach(pt => bounds.extend(pt));
            const poly = new google.maps.Polyline({{
                path: r.pts, geodesic: true, map,
                strokeColor: r.color, strokeOpacity: 1.0, strokeWeight: 3,
            }});
            poly.addListener('click', e => {{
                infoWindow.setContent(
                    '<strong>Route: ' + r.name + '</strong><br>' + r.pts.length + ' points'
                );
                infoWindow.setPosition(e.latLng);
                infoWindow.open(map);
            }});

            const row = document.createElement('div');
            row.className = 'item';
            const cb = document.createElement('input');
            cb.type = 'checkbox'; cb.checked = true;
            cb.onchange = () => poly.setMap(cb.checked ? map : null);
            const sw = document.createElement('div');
            sw.className = 'swatch'; sw.style.background = r.color;
            const lbl = document.createElement('label');
            lbl.title = r.name; lbl.textContent = r.name;
            lbl.onclick = () => {{
                const b = new google.maps.LatLngBounds();
                r.pts.forEach(pt => b.extend(pt));
                map.fitBounds(b);
            }};
            row.append(cb, sw, lbl);
            rteList.appendChild(row);
        }});

        // --- Tracks ---
        const trkList = document.getElementById('trk-list');
        trackData.forEach(t => {{
            const segPolys = t.segs.map(seg => {{
                seg.forEach(pt => bounds.extend(pt));
                const poly = new google.maps.Polyline({{
                    path: seg, geodesic: true, map,
                    strokeColor: t.color, strokeOpacity: 0.85, strokeWeight: 2,
                }});
                poly.addListener('click', e => {{
                    infoWindow.setContent(
                        '<strong>Track: ' + t.name + '</strong><br>' + t.totalPts + ' points'
                    );
                    infoWindow.setPosition(e.latLng);
                    infoWindow.open(map);
                }});
                return poly;
            }});

            const row = document.createElement('div');
            row.className = 'item';
            const cb = document.createElement('input');
            cb.type = 'checkbox'; cb.checked = true;
            cb.onchange = () => segPolys.forEach(p => p.setMap(cb.checked ? map : null));
            const sw = document.createElement('div');
            sw.className = 'swatch'; sw.style.background = t.color;
            const lbl = document.createElement('label');
            lbl.title = t.name; lbl.textContent = t.name;
            lbl.onclick = () => {{
                const b = new google.maps.LatLngBounds();
                t.segs.forEach(seg => seg.forEach(pt => b.extend(pt)));
                map.fitBounds(b);
            }};
            const pts = document.createElement('span');
            pts.className = 'pts'; pts.textContent = t.totalPts + ' pts';
            row.append(cb, sw, lbl, pts);
            trkList.appendChild(row);
        }});

        map.fitBounds(bounds);

        // Zoom to MCenter waypoint if present
        const mcenter = waypointData.find(w => w.name === 'MCenter');
        if (mcenter) {{
            map.setCenter({{ lat: mcenter.lat, lng: mcenter.lng }});
            map.setZoom(50);
        }}
    }}
</script>
<script async defer
    src="https://maps.googleapis.com/maps/api/js?key={api_key}&callback=initMap">
</script>
</body>
</html>'''


def main():
    gpx_file = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_FILE

    if not os.path.exists(gpx_file):
        print(f"File not found: {gpx_file}")
        sys.exit(1)

    print(f"Parsing {gpx_file} ...")
    waypoints, routes, tracks = parse_gpx(gpx_file)
    print(f"  {len(waypoints)} waypoints, {len(routes)} routes, {len(tracks)} tracks")

    html = build_html(waypoints, routes, tracks)

    with tempfile.NamedTemporaryFile(mode='w', suffix='.html',
                                     delete=False, encoding='utf-8') as f:
        f.write(html)
        temp_path = f.name

    webbrowser.open(f'file://{temp_path}')
    print(f"Map opened in browser: {temp_path}")
    if not os.environ.get("GOOGLE_MAPS_API_KEY"):
        print("Tip: Set GOOGLE_MAPS_API_KEY environment variable for full map tiles.")


if __name__ == "__main__":
    main()
