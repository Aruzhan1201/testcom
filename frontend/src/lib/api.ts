import type { ConfigureRequest, ConfigureResponse } from "./types";

export async function configure(payload: ConfigureRequest): Promise<ConfigureResponse> {
  const response = await fetch("/api/configure", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error("Failed to generate configuration");
  }

  return response.json() as Promise<ConfigureResponse>;
}
