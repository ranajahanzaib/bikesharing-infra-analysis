import type { AtlasDataset, Overview } from "@/lib/types";

async function getJSON<T>(path: string): Promise<T> {
  const response = await fetch(path, {
    headers: { Accept: "application/json" },
    cache: "no-store",
  });
  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as {
      error?: { message?: string };
    } | null;
    throw new Error(
      body?.error?.message ?? `Request failed (${response.status})`,
    );
  }
  return (await response.json()) as T;
}

export function getAtlas(filters: {
  query: string;
  minTrips: number;
}): Promise<AtlasDataset> {
  const params = new URLSearchParams();
  if (filters.query.trim()) params.set("q", filters.query.trim());
  if (filters.minTrips > 0) params.set("min_trips", String(filters.minTrips));
  const suffix = params.size ? `?${params.toString()}` : "";
  return getJSON<AtlasDataset>(`/api/v1/atlas${suffix}`);
}

export function getOverview(): Promise<Overview> {
  return getJSON<Overview>("/api/v1/overview");
}
