
const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:5001"
).replace(/\/$/, "");

export async function getPublicOperators() {
  const response = await fetch(
    `${API_BASE_URL}/api/public/operators?page=1&per_page=100`
  );

  if (!response.ok) {
    throw new Error(`Unable to load businesses. HTTP ${response.status}`);
  }

  const result = await response.json();

  if (result.status !== "success") {
    throw new Error(result.message || "Unable to load public directory.");
  }

  return result.operators || [];
}
