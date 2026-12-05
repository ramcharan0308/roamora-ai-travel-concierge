"use client";

import * as React from "react";
import {
  MapContainer,
  Marker,
  Polyline,
  Popup,
  TileLayer,
  useMap,
} from "react-leaflet";
import "leaflet/dist/leaflet.css";
import { DivIcon, latLngBounds } from "leaflet";
import { formatInr, type MapMarkerItem } from "@/lib/workspaceHelpers";

const DAY_COLORS = ["#122F29", "#C97652", "#164E43", "#6B4F3B", "#2D6A4F", "#8C5E3C"];

function dayColor(day: number): string {
  return DAY_COLORS[(day - 1) % DAY_COLORS.length];
}

function createDayMarkerIcon(day: number, index: number) {
  const bg = dayColor(day);
  return new DivIcon({
    className: "roamora-map-marker",
    html: `<div style="background:${bg};color:#F6F4EE;border:2px solid #FFFFFF;border-radius:9999px;width:26px;height:26px;display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:700;box-shadow:0 2px 6px rgba(18,47,41,0.35);">${index}</div>`,
    iconSize: [26, 26],
    iconAnchor: [13, 13],
  });
}

function MapController({
  markers,
  fitTrigger,
}: {
  markers: MapMarkerItem[];
  fitTrigger: number;
}) {
  const map = useMap();

  React.useEffect(() => {
    const timer = window.setTimeout(() => {
      map.invalidateSize();
    }, 120);
    return () => window.clearTimeout(timer);
  }, [map, fitTrigger]);

  React.useEffect(() => {
    if (markers.length === 0) return;
    if (markers.length === 1) {
      map.setView([markers[0].lat, markers[0].lon], 12);
      return;
    }
    const bounds = latLngBounds(markers.map((m) => [m.lat, m.lon] as [number, number]));
    map.fitBounds(bounds, { padding: [36, 36], maxZoom: 13 });
  }, [map, markers, fitTrigger]);

  return null;
}

interface WorkspaceMapProps {
  markers: MapMarkerItem[];
  fitTrigger: number;
  onTileError: () => void;
}

export default function WorkspaceMap({
  markers,
  fitTrigger,
  onTileError,
}: WorkspaceMapProps) {
  const center: [number, number] =
    markers.length > 0 ? [markers[0].lat, markers[0].lon] : [10.0889, 77.0595];
  const polylinePositions: [number, number][] = markers.map((m) => [m.lat, m.lon]);

  return (
    <MapContainer
      center={center}
      zoom={10}
      scrollWheelZoom={false}
      className="h-full w-full rounded-2xl z-0"
    >
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        eventHandlers={{
          tileerror: () => onTileError(),
        }}
      />
      <MapController markers={markers} fitTrigger={fitTrigger} />

      {markers.map((marker, idx) => (
        <Marker
          key={marker.id}
          position={[marker.lat, marker.lon]}
          icon={createDayMarkerIcon(marker.dayNumber, idx + 1)}
        >
          <Popup>
            <div className="min-w-[180px] space-y-1 text-xs text-[#172522]">
              <p className="font-semibold text-[#122F29]">
                Day {marker.dayNumber} · {marker.title}
              </p>
              <p className="text-[#4E5F5A] capitalize">
                {marker.category} · {marker.destination}
              </p>
              <p className="font-mono text-[11px] text-[#4E5F5A]">
                {marker.startTime}–{marker.endTime} ·{" "}
                {marker.costInr === 0 ? "Free" : formatInr(marker.costInr)}
              </p>
              {marker.explanation && (
                <p className="text-[11px] leading-snug text-[#4E5F5A]">
                  {marker.explanation}
                </p>
              )}
            </div>
          </Popup>
        </Marker>
      ))}

      {polylinePositions.length > 1 && (
        <Polyline
          positions={polylinePositions}
          pathOptions={{
            color: "#164E43",
            weight: 3,
            opacity: 0.75,
            dashArray: "6 8",
          }}
        />
      )}
    </MapContainer>
  );
}
