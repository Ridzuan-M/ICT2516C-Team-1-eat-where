// Restaurant location map (FR-RV03). Leaflet + OpenStreetMap — keyless (no
// secret, SR-10) and CSP-friendly: tiles load as https images (allowed by our
// img-src) and the JS is in our own bundle. A CircleMarker avoids Leaflet's
// bundler-broken default marker icon.
import { MapContainer, TileLayer, CircleMarker, Popup } from "react-leaflet";
import "leaflet/dist/leaflet.css";

export default function MapView({ lat, lng, name }) {
  if (lat == null || lng == null) return null;

  return (
    <MapContainer
      center={[lat, lng]}
      zoom={15}
      scrollWheelZoom={false}
      style={{ height: 240, borderRadius: 8, margin: "0.5rem 0" }}
    >
      <TileLayer
        attribution="&copy; OpenStreetMap contributors"
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <CircleMarker center={[lat, lng]} radius={10}>
        <Popup>{name}</Popup>
      </CircleMarker>
    </MapContainer>
  );
}
