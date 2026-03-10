import { useEffect, useMemo, useRef } from "react";
import {
  Cartesian3,
  Color,
  createOsmBuildingsAsync,
  GeoJsonDataSource,
  Ion,
  Math as CesiumMath,
  ScreenSpaceEventHandler,
  ScreenSpaceEventType,
  Terrain,
  Viewer,
} from "cesium";

function colorFromCategory(category) {
  if (category === "high") return Color.RED.withAlpha(0.6);
  if (category === "medium") return Color.YELLOW.withAlpha(0.55);
  return Color.LIME.withAlpha(0.45);
}

function toFeatureCollection(cells) {
  return {
    type: "FeatureCollection",
    features: cells.map((cell) => ({
      type: "Feature",
      geometry: cell.geometry_geojson,
      properties: {
        id: cell.id,
        ward: cell.ward_name,
        risk_score: cell.risk_score,
        water_depth_m: cell.water_depth_m,
        drain_capacity_m3: cell.adjusted_drain_capacity_m3 ?? cell.drain_capacity_m3,
        category: cell.category,
        extrusion_height_m: cell.extrusion_height_m ?? Math.max(0.2, (cell.water_depth_m || 0) * 14),
      },
    })),
  };
}

export default function CesiumFloodMap({ cells, loading, focusLabel }) {
  const viewerContainer = useRef(null);
  const viewerRef = useRef(null);
  const hoverRef = useRef(null);

  const collection = useMemo(() => toFeatureCollection(cells), [cells]);

  useEffect(() => {
    if (!viewerContainer.current || viewerRef.current) {
      return;
    }

    Ion.defaultAccessToken = import.meta.env.VITE_CESIUM_ION_TOKEN || "";

    const viewer = new Viewer(viewerContainer.current, {
      animation: false,
      timeline: false,
      geocoder: false,
      baseLayerPicker: true,
      terrain: Terrain.fromWorldTerrain(),
    });

      viewer.camera.flyTo({
        destination: Cartesian3.fromDegrees(77.209, 28.6139, 12000),
        orientation: {
          heading: CesiumMath.toRadians(0),
          pitch: CesiumMath.toRadians(-45),
          roll: 0,
        },
      });

    createOsmBuildingsAsync().then((tileset) => viewer.scene.primitives.add(tileset));

    const handler = new ScreenSpaceEventHandler(viewer.scene.canvas);
    handler.setInputAction((event) => {
      const picked = viewer.scene.pick(event.endPosition);
      if (picked?.id?.properties) {
        const p = picked.id.properties;
        hoverRef.current.innerHTML =
          `<b>Cell:</b> ${p.id.getValue()}<br>` +
          `<b>Ward:</b> ${p.ward.getValue()}<br>` +
          `<b>Risk:</b> ${p.risk_score.getValue()}<br>` +
          `<b>Depth:</b> ${p.water_depth_m.getValue()} m<br>` +
          `<b>Drain:</b> ${p.drain_capacity_m3.getValue()} m3`;
      }
    }, ScreenSpaceEventType.MOUSE_MOVE);

    viewerRef.current = { viewer, handler };

    return () => {
      handler.destroy();
      viewer.destroy();
      viewerRef.current = null;
    };
  }, []);

  useEffect(() => {
    async function refreshLayer() {
      if (!viewerRef.current) return;
      const { viewer } = viewerRef.current;
      viewer.dataSources.removeAll();
      const source = await GeoJsonDataSource.load(collection);
      viewer.dataSources.add(source);

      source.entities.values.forEach((entity) => {
        const category = entity.properties?.category?.getValue();
        const extrusionHeight = entity.properties?.extrusion_height_m?.getValue() || 0.2;
        entity.polygon.material = colorFromCategory(category);
        entity.polygon.height = 0;
        entity.polygon.extrudedHeight = extrusionHeight;
        entity.polygon.outline = false;
      });

      if (source.entities.values.length > 0) {
        viewer.zoomTo(source);
      }
    }

    refreshLayer();
  }, [collection]);

  return (
    <section className="panel map-panel">
      <h3>3D Flood Prediction {focusLabel ? `| ${focusLabel}` : ""} {loading ? "(Updating...)" : ""}</h3>
      <div ref={viewerContainer} className="map-canvas" />
      <div ref={hoverRef} className="hover-card">Hover a cell to inspect risk details.</div>
    </section>
  );
}
