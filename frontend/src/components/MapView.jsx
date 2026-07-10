// Restaurant location map (FR-RV03). Leaflet + OpenStreetMap — keyless (no
// secret, SR-10) and CSP-friendly: tiles load as https images (allowed by our
// img-src) and the JS is in our own bundle. A CircleMarker avoids Leaflet's
// bundler-broken default marker icon.
import { MapContainer, TileLayer, CircleMarker, Popup } from "react-leaflet";
import "leaflet/dist/leaflet.css";

export default function MapView({ lat, lng, name }) {
  // The API returns coords as strings (e.g. "1.3010000"); coerce and guard.
  const latitude = lat == null ? NaN : Number(lat);
  const longitude = lng == null ? NaN : Number(lng);
  if (Number.isNaN(latitude) || Number.isNaN(longitude)) return null;

  return (
    <MapContainer
      center={[latitude, longitude]}
      zoom={15}
      scrollWheelZoom={false}
      style={{ height: 240, borderRadius: 8, margin: "0.5rem 0" }}
    >
      <TileLayer
        attribution="&copy; OpenStreetMap contributors"
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <CircleMarker center={[latitude, longitude]} radius={10}>
        <Popup>{name}</Popup>
      </CircleMarker>
    </MapContainer>
  );
}
