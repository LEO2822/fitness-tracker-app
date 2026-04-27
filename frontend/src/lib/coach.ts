import { env } from '$env/dynamic/public';
import type { Activity, ChatMsg, CoachPlan, Profile } from './types';

export const DISCLAIMER =
	"I'm an AI coach, not a medical professional. For pain, injury, or health conditions, please see a doctor.";

interface AskCoachArgs {
	profile: Profile;
	activities: Activity[];
	history: ChatMsg[];
	userMessage: string;
	conversationId?: string;
}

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
	type: 'partial' | 'final' | 'error' | 'text';
	output?: CoachOutput;
	message?: string;
	delta?: string;
}

export interface ConversationSummary {
	id: string;
	title: string | null;
	createdAt: string;
	updatedAt: string;
}

export interface StoredMessage {
	id: string;
	conversationId: string;
	role: 'user' | 'coach';
	content: string;
	createdAt: string;
}

const API_BASE_URL = env.PUBLIC_API_BASE_URL || 'http://localhost:8000';

export interface FetchOptions {
	signal?: AbortSignal;
}

export async function postCheck(
	text: string,
	options: FetchOptions = {}
): Promise<{ ok: boolean; why?: string }> {
	const response = await fetch(`${API_BASE_URL}/api/coach/safety-check`, {
		method: 'POST',
		headers: {
			'Content-Type': 'application/json'
		},
		body: JSON.stringify({ text }),
		signal: options.signal
	});

	if (!response.ok) {
		throw new Error('Safety check failed.');
	}

	const result = (await response.json()) as { safe: boolean; reason?: string };
	return { ok: result.safe, why: result.reason };
}

export async function* askCoachStream(
	args: AskCoachArgs,
	options: FetchOptions = {}
): AsyncGenerator<CoachStreamEvent> {
	const response = await fetch(`${API_BASE_URL}/api/coach/stream`, {
		method: 'POST',
		headers: {
			'Content-Type': 'application/json',
			Accept: 'text/event-stream'
		},
		body: JSON.stringify({
			profile: args.profile,
			activities: args.activities,
			history: args.history.map(({ role, content }) => ({ role, content })),
			userMessage: args.userMessage,
			...(args.conversationId ? { conversationId: args.conversationId } : {})
		}),
		signal: options.signal
	});

	if (!response.ok || !response.body) {
		throw new Error('Coach backend request failed.');
	}

	const reader = response.body.getReader();
	const decoder = new TextDecoder();
	let buffer = '';

	try {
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
	} finally {
		await reader.cancel().catch(() => {});
	}
}

export async function createConversation(
	title: string | null = null,
	options: FetchOptions = {}
): Promise<ConversationSummary> {
	const response = await fetch(`${API_BASE_URL}/api/conversations`, {
		method: 'POST',
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify(title === null ? {} : { title }),
		signal: options.signal
	});
	if (!response.ok) throw new Error('Could not create conversation.');
	return (await response.json()) as ConversationSummary;
}

export async function listConversations(
	options: FetchOptions & { limit?: number; offset?: number } = {}
): Promise<ConversationSummary[]> {
	const url = new URL(`${API_BASE_URL}/api/conversations`);
	if (options.limit !== undefined) url.searchParams.set('limit', String(options.limit));
	if (options.offset !== undefined) url.searchParams.set('offset', String(options.offset));
	const response = await fetch(url, { signal: options.signal });
	if (!response.ok) throw new Error('Could not load conversations.');
	return (await response.json()) as ConversationSummary[];
}

export async function fetchConversationMessages(
	conversationId: string,
	options: FetchOptions = {}
): Promise<StoredMessage[]> {
	const response = await fetch(
		`${API_BASE_URL}/api/conversations/${encodeURIComponent(conversationId)}/messages`,
		{ signal: options.signal }
	);
	if (response.status === 404) return [];
	if (!response.ok) throw new Error('Could not load conversation messages.');
	return (await response.json()) as StoredMessage[];
}

function parseSseEvent(block: string): CoachStreamEvent | null {
	const data = block
		.split('\n')
		.find((line) => line.startsWith('data: '))
		?.slice(6);

	if (!data) return null;
	return JSON.parse(data) as CoachStreamEvent;
}
