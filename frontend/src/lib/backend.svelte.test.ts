import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { createBackendProbe } from './backend.svelte';

const HEALTH_OK = () =>
	new Response(JSON.stringify({ status: 'ok', db: 'ready', ts: '2026-04-27T00:00:00Z' }), {
		status: 200,
		headers: { 'Content-Type': 'application/json' }
	});

describe('BackendProbe', () => {
	beforeEach(() => {
		vi.useFakeTimers();
	});

	afterEach(() => {
		vi.useRealTimers();
		vi.restoreAllMocks();
	});

	it('starts in the loading state before the first probe completes', () => {
		vi.stubGlobal('fetch', vi.fn().mockResolvedValue(HEALTH_OK()));
		const probe = createBackendProbe({ url: '/health', timeoutMs: 100 });
		expect(probe.state).toBe('loading');
		probe.stop();
	});

	it('transitions to ready when /health succeeds', async () => {
		const fetchMock = vi.fn().mockResolvedValue(HEALTH_OK());
		vi.stubGlobal('fetch', fetchMock);

		const probe = createBackendProbe({ url: '/health', timeoutMs: 100 });
		await probe.start();

		expect(probe.state).toBe('ready');
		expect(fetchMock).toHaveBeenCalledWith(
			'/health',
			expect.objectContaining({ signal: expect.any(AbortSignal) })
		);
		probe.stop();
	});

	it('transitions to offline when /health rejects', async () => {
		vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('ECONNREFUSED')));

		const probe = createBackendProbe({ url: '/health', timeoutMs: 100 });
		await probe.start();

		expect(probe.state).toBe('offline');
		probe.stop();
	});

	it('aborts the in-flight probe when retry is invoked', async () => {
		let captured: AbortSignal | undefined;
		const fetchMock = vi.fn().mockImplementation((_url: string, init: RequestInit) => {
			captured = init.signal as AbortSignal;
			return new Promise(() => {
				/* never resolves */
			});
		});
		vi.stubGlobal('fetch', fetchMock);

		const probe = createBackendProbe({ url: '/health', timeoutMs: 10_000 });
		void probe.start();
		await Promise.resolve();

		fetchMock.mockResolvedValue(HEALTH_OK());
		const retryPromise = probe.retry();

		expect(captured?.aborted).toBe(true);

		await retryPromise;
		expect(probe.state).toBe('ready');
		probe.stop();
	});

	it('clears the polling interval when stop() is called', async () => {
		const fetchMock = vi.fn().mockRejectedValue(new Error('down'));
		vi.stubGlobal('fetch', fetchMock);

		const probe = createBackendProbe({
			url: '/health',
			timeoutMs: 100,
			pollIntervalMs: 50
		});
		await probe.start();
		expect(probe.state).toBe('offline');

		const callsBefore = fetchMock.mock.calls.length;
		probe.stop();
		await vi.advanceTimersByTimeAsync(500);
		expect(fetchMock.mock.calls.length).toBe(callsBefore);
	});
});
