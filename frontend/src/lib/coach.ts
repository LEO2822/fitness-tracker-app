import { API_BASE_URL } from './api';
import type { CoachPlan } from './types';

export const DISCLAIMER =
	"I'm an AI coach, not a medical professional. For pain, injury, or health conditions, please see a doctor.";

export interface CoachOutput {
	reply: string;
	plan: CoachPlan;
	chips: string[];
	safety: {
		safe: boolean;
		reason?: string;
	};
}

export interface CoachStreamEvent {
	type: 'partial' | 'final' | 'error';
	output?: CoachOutput;
	message?: string;
}

export async function postCheck(text: string): Promise<{ ok: boolean; why?: string }> {
	const response = await fetch(`${API_BASE_URL}/api/coach/safety-check`, {
		method: 'POST',
		headers: {
			'Content-Type': 'application/json'
		},
		body: JSON.stringify({ text })
	});

	if (!response.ok) {
		throw new Error('Safety check failed.');
	}

	const result = (await response.json()) as { safe: boolean; reason?: string };
	return { ok: result.safe, why: result.reason };
}

export async function* askCoachStream(
	userMessage: string,
	conversationId: string
): AsyncGenerator<CoachStreamEvent> {
	const response = await fetch(`${API_BASE_URL}/api/coach/stream`, {
		method: 'POST',
		headers: {
			'Content-Type': 'application/json',
			Accept: 'text/event-stream'
		},
		body: JSON.stringify({ userMessage, conversationId })
	});

	if (!response.ok || !response.body) {
		throw new Error('Coach backend request failed.');
	}

	const reader = response.body.getReader();
	const decoder = new TextDecoder();
	let buffer = '';

	while (true) {
		const { value, done } = await reader.read();
		buffer += decoder.decode(value, { stream: !done });
		const parts = buffer.split('\n\n');
		buffer = parts.pop() ?? '';

		for (const part of parts) {
			const event = parseSseEvent(part);
			if (event) yield event;
		}

		if (done) break;
	}

	const finalEvent = parseSseEvent(buffer);
	if (finalEvent) yield finalEvent;
}

function parseSseEvent(block: string): CoachStreamEvent | null {
	const data = block
		.split('\n')
		.filter((line) => line.startsWith('data:'))
		.map((line) => line.replace(/^data: ?/, ''))
		.join('\n');

	if (!data) return null;
	return JSON.parse(data) as CoachStreamEvent;
}
