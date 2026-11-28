export type InfrastructureClass = "protected" | "painted" | "shared";
export type EvidenceQuality = "synthetic_demo" | "observed" | "modeled";

export interface Station {
  id: string;
  name: string;
  x: number;
  y: number;
  trips: number;
  protected_km: number;
  connected: boolean;
}

export interface NetworkSegment {
  a: string;
  b: string;
  class: InfrastructureClass;
}

export interface FeatureCollection {
  type: "FeatureCollection";
  features: Array<{
    type: "Feature";
    id?: string | number;
    geometry:
      | { type: "Point"; coordinates: [number, number] }
      | { type: "LineString"; coordinates: [number, number][] };
    properties: Record<string, string | number | boolean | null>;
  }>;
}

export interface AtlasMetadata {
  dataset_snapshot: string;
  analysis_version: string;
  effective_date: string | null;
  coverage_start: string | null;
  coverage_end: string | null;
  sample_size: number;
  metric_definition: string;
  evidence_quality: EvidenceQuality;
  warnings: string[];
}

export interface AtlasDataset {
  label: string;
  description: string;
  metadata: AtlasMetadata;
  stations: Station[];
  segments: NetworkSegment[];
  geojson?: FeatureCollection;
}

export interface Overview {
  evidence_quality: EvidenceQuality;
  station_count: number;
  illustrative_trip_count: number;
  connected_station_share: number;
  metric_definition: string;
  warnings: string[];
}
