import { afterEach, describe, expect, it, vi } from 'vitest';
import { askCoachStream, postCheck } from './coach';
import type { Activity, ChatMsg, Profile } from './types';

afterEach(() => {
	vi.restoreAllMocks();
});

const PROFILE: Profile = {
	name: 'Asha',
	age: 31,
	level: 'intermediate',
	goal: 'build_endurance',
	weeklyHours: 4
};

const baseArgs = {
	profile: PROFILE,
	activities: [] as Activity[],
	history: [] as ChatMsg[],
	userMessage: 'Plan my week'
};

function sseBody(events: string[]): ReadableStream<Uint8Array> {
	const encoder = new TextEncoder();
	return new ReadableStream({
		start(controller) {
			for (const e of events) {
				controller.enqueue(encoder.encode(`event: partial\ndata: ${e}\n\n`));
			}
			controller.close();
		}
	});
}

describe('postCheck', () => {
	it('forwards the AbortSignal to fetch', async () => {
		const fetchMock = vi.fn().mockResolvedValue(
			new Response(JSON.stringify({ safe: true }), {
				status: 200,
				headers: { 'Content-Type': 'application/json' }
			})
		);
		vi.stubGlobal('fetch', fetchMock);

		const ctrl = new AbortController();
		await postCheck('hi', { signal: ctrl.signal });

		expect(fetchMock).toHaveBeenCalledWith(
			expect.stringContaining('/api/coach/safety-check'),
			expect.objectContaining({ signal: ctrl.signal })
		);
	});
});

describe('askCoachStream', () => {
	it('passes the AbortSignal through to fetch', async () => {
		const fetchMock = vi.fn().mockResolvedValue(
			new Response(sseBody(['{"type":"final"}']), {
				status: 200,
				headers: { 'Content-Type': 'text/event-stream' }
			})
		);
		vi.stubGlobal('fetch', fetchMock);

		const ctrl = new AbortController();
		const iter = askCoachStream(baseArgs, { signal: ctrl.signal });
		await iter.next();
		await iter.next();

		expect(fetchMock).toHaveBeenCalledWith(
			expect.stringContaining('/api/coach/stream'),
			expect.objectContaining({ signal: ctrl.signal })
		);
	});

	it('cancels the underlying reader when iteration finishes early', async () => {
		const cancelled = vi.fn();
		const stream = new ReadableStream<Uint8Array>({
			start(controller) {
				const enc = new TextEncoder();
				controller.enqueue(enc.encode('event: partial\ndata: {"type":"partial"}\n\n'));
			},
			cancel() {
				cancelled();
			}
		});
		vi.stubGlobal(
			'fetch',
			vi.fn().mockResolvedValue(
				new Response(stream, {
					status: 200,
					headers: { 'Content-Type': 'text/event-stream' }
				})
			)
		);

		const iter = askCoachStream(baseArgs);
		await iter.next();
		await iter.return(undefined);

		expect(cancelled).toHaveBeenCalled();
	});
});
