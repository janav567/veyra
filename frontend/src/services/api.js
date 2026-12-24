import { API_ENDPOINTS } from "./contracts";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, "") ||
  (import.meta.env.PROD ? "" : "http://localhost:8000");

async function parseErrorMessage(response, fallback) {
  try {
    const body = await response.json();
    if (body?.error?.message) {
      return body.error.message;
    }
  } catch {
    // Ignore non-JSON error bodies
  }
  return `${fallback} (status ${response.status})`;
}

export async function fetchHealth(signal) {
  const response = await fetch(`${API_BASE_URL}${API_ENDPOINTS.health}`, {
    signal,
  });

  if (!response.ok) {
    throw new Error(`Health check failed with status ${response.status}`);
  }

  return response.json();
}

export async function analyzeGarmentImage(payload, signal) {
  const response = await fetch(
    `${API_BASE_URL}${API_ENDPOINTS.analyzeGarment}`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      signal,
    }
  );

  if (!response.ok) {
    const message = await parseErrorMessage(response, "Photo analysis failed");
    throw new Error(message);
  }

  return response.json();
}

export function resolveApiUrl(path) {
  if (!path) return "";
  if (path.startsWith("http://") || path.startsWith("https://")) return path;
  return `${API_BASE_URL}${path.startsWith("/") ? path : `/${path}`}`;
}

export function resolveListingImageUrl(imageRef) {
  if (!imageRef) return "";
  if (imageRef.startsWith("http://") || imageRef.startsWith("https://")) {
    return imageRef;
  }
  if (imageRef.startsWith("sample-images/")) {
    const filename = imageRef.slice("sample-images/".length);
    return `${API_BASE_URL}/api/sample-images/${encodeURIComponent(filename)}`;
  }
  return resolveApiUrl(imageRef);
}

export async function fetchListings(
  { route, category, max_price_inr } = {},
  signal
) {
  const params = new URLSearchParams();
  if (route) params.set("route", route);
  if (category) params.set("category", category);
  if (
    max_price_inr !== undefined &&
    max_price_inr !== null &&
    max_price_inr !== ""
  ) {
    params.set("max_price_inr", String(max_price_inr));
  }
  const qs = params.toString();
  const url = `${API_BASE_URL}${API_ENDPOINTS.listings}${qs ? `?${qs}` : ""}`;
  const response = await fetch(url, { signal });

  if (!response.ok) {
    const message = await parseErrorMessage(response, "Could not load listings");
    throw new Error(message);
  }

  return response.json();
}

export async function fetchListingById(listingId, signal) {
  const response = await fetch(
    `${API_BASE_URL}${API_ENDPOINTS.listings}/${encodeURIComponent(listingId)}`,
    { signal }
  );

  if (!response.ok) {
    const message = await parseErrorMessage(response, "Could not load listing");
    throw new Error(message);
  }

  return response.json();
}

export async function fetchTryOnConfig(visitorId, signal) {
  const response = await fetch(
    `${API_BASE_URL}${API_ENDPOINTS.tryOnJobs}/config`,
    {
      headers: visitorId ? { "X-Visitor-Id": visitorId } : undefined,
      signal,
    }
  );

  if (!response.ok) {
    const message = await parseErrorMessage(
      response,
      "Could not load try-on configuration"
    );
    throw new Error(message);
  }

  return response.json();
}

export async function submitTryOn(payload, visitorId, signal) {
  const headers = { "Content-Type": "application/json" };
  if (visitorId) {
    headers["X-Visitor-Id"] = visitorId;
  }

  const response = await fetch(`${API_BASE_URL}${API_ENDPOINTS.tryOnJobs}`, {
    method: "POST",
    headers,
    body: JSON.stringify(payload),
    signal,
  });

  if (!response.ok) {
    const message = await parseErrorMessage(response, "Virtual try-on failed");
    throw new Error(message);
  }

  return response.json();
}

export async function rankRecommendations(payload, signal) {
  const response = await fetch(
    `${API_BASE_URL}${API_ENDPOINTS.rankRecommendations}`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      signal,
    }
  );

  if (!response.ok) {
    const message = await parseErrorMessage(response, "Ranking failed");
    throw new Error(message);
  }

  return response.json();
}

export async function evaluateGarment(payload, signal) {
  const response = await fetch(`${API_BASE_URL}${API_ENDPOINTS.evaluate}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal,
  });

  if (!response.ok) {
    const message = await parseErrorMessage(response, "Evaluation failed");
    throw new Error(message);
  }

  return response.json();
}
