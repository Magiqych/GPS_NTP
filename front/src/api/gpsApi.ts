import { REST_BASE_URL } from "../app/constants";
import type { GpsCurrent, GpsSatelliteResponse } from "../app/types";

async function fetchJson<T>(path: string): Promise<T> {
  const response = await fetch(`${REST_BASE_URL}${path}`);
  if (!response.ok) {
    throw new Error(`API request failed: ${response.status}`);
  }
  return (await response.json()) as T;
}

export async function getGpsCurrent(): Promise<GpsCurrent> {
  return fetchJson<GpsCurrent>("/api/gps/current");
}

export async function getGpsSatellites(): Promise<GpsSatelliteResponse> {
  return fetchJson<GpsSatelliteResponse>("/api/gps/satellites");
}

export async function healthCheck(): Promise<{ status: string }> {
  return fetchJson<{ status: string }>("/health");
}
