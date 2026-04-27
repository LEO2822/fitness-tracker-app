import { env } from '$env/dynamic/public';

export const API_BASE_URL = env.PUBLIC_API_BASE_URL || 'http://localhost:8000';

export async function apiFetch(path: string, init?: RequestInit): Promise<Response> {
	const response = await fetch(`${API_BASE_URL}${path}`, {
		...init,
		headers: {
			'Content-Type': 'application/json',
			...(init?.headers ?? {})
		}
	});

	if (!response.ok) {
		throw new Error(`Backend request failed (${response.status}).`);
	}

	return response;
}

export async function apiJson<T>(path: string, init?: RequestInit): Promise<T> {
	const response = await apiFetch(path, init);
	return (await response.json()) as T;
}
