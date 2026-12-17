const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:5001"
).replace(/\/$/, "");

// Get all approved public businesses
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

// Get one business by local ID
export async function getPublicOperatorById(id) {
  if (!id) {
    throw new Error("Business ID is required.");
  }

  const operators = await getPublicOperators();

  return (
    operators.find(
      (operator) => String(operator.id) === String(id)
    ) || null
  );
}

// Get public rooms using the source operator ID
export async function getPublicOperatorRooms(sourceOperatorId) {
  if (!sourceOperatorId) {
    throw new Error("Source operator ID is required.");
  }

  const response = await fetch(
    `${API_BASE_URL}/api/public/operators/${encodeURIComponent(
      sourceOperatorId
    )}/rooms`
  );

  if (!response.ok) {
    throw new Error(`Unable to load rooms. HTTP ${response.status}`);
  }

  const result = await response.json();

  if (result.status !== "success") {
    throw new Error(result.message || "Unable to load public rooms.");
  }

  return result.rooms || [];
}