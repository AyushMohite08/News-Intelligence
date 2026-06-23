const BASE = process.env.EXPO_PUBLIC_API_URL || "http://localhost:8000";
// console.log("API Base URL:", BASE);

// console.log(process.env);
// console.log(process.env.EXPO_PUBLIC_API_URL);

export async function fetchStories(category = null, region = null, limit = 20) {
  const params = new URLSearchParams();
  if (category) params.append("category", category);
  if (region)   params.append("region", region);
  params.append("limit", limit);

  const res = await fetch(`${BASE}/stories?${params}`);
  if (!res.ok) throw new Error(`API error ${res.status}`);
  const data = await res.json();
  return data.stories;
}

export async function fetchStory(clusterId) {
  const res = await fetch(`${BASE}/stories/${clusterId}`);
  if (!res.ok) throw new Error(`API error ${res.status}`);
  return res.json();
}

export async function fetchCategories() {
  const res = await fetch(`${BASE}/categories`);
  if (!res.ok) throw new Error(`API error ${res.status}`);
  const data = await res.json();
  return data.categories;
}