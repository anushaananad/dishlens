import axios from "axios";

// Your Hugging Face Space URL.
// Set VITE_API_URL in a .env.local file for local dev,
// or in your GitHub repo secrets for the Pages deploy action.
const HF_BASE = import.meta.env.VITE_API_URL ?? "https://YOUR_HF_USERNAME-dishlens-clip.hf.space";

const client = axios.create({ baseURL: HF_BASE });

function normaliseError(err) {
  const serverDetail = err?.response?.data?.detail;
  if (serverDetail) {
    const msg = typeof serverDetail === "string"
      ? serverDetail
      : JSON.stringify(serverDetail);
    throw new Error(msg);
  }
  if (err?.code === "ERR_NETWORK" || !err?.response) {
    throw new Error("network error: could not reach the server");
  }
  throw new Error(err?.message ?? "Unknown error");
}

export async function identifyDish(base64, mediaType = "image/jpeg") {
  if (!base64 || typeof base64 !== "string") {
    throw new Error("No image received — please select or drop a photo and try again.");
  }
  try {
    const { data } = await client.post("/identify", {
      image_base64: base64,
      media_type: mediaType,
    });
    return data;
  } catch (err) {
    normaliseError(err);
  }
}

export async function searchRecipes(dish, number = 9) {
  try {
    const { data } = await client.post("/recipes/search", { dish, number });
    return data;
  } catch (err) {
    normaliseError(err);
  }
}

export async function getNutrition(id) {
  try {
    const { data } = await client.get(`/recipes/${id}/nutrition`);
    return data;
  } catch (err) {
    normaliseError(err);
  }
}

export async function getSimilar(id) {
  try {
    const { data } = await client.get(`/recipes/${id}/similar`);
    return data;
  } catch (err) {
    normaliseError(err);
  }
}
