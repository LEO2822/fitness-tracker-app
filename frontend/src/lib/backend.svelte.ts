/**
 * Backend reachability probe.
 *
 * Polls a health endpoint with an `AbortController`-bound `fetch` to detect
 * whether the FastAPI server is reachable. Exposes a reactive `state` that
 * Svelte components can drive UI from:
 *
 *   - `loading`  — initial probe in flight
 *   - `ready`    — last probe returned 2xx
 *   - `offline`  — last probe failed, timed out, or returned non-2xx
 *
 * On `offline`, the probe automatically retries on a polling interval. The
 * caller can also drive a manual reconnect via `retry()`. `stop()` releases
 * the in-flight request and the polling timer — call this from a component
 * `$effect` cleanup so unit tests and HMR don't leak handles.
 */

export type BackendState = 'loading' | 'offline' | 'ready';

export interface BackendProbeOptions {
	url: string;
	timeoutMs?: number;
	pollIntervalMs?: number;
}

export interface BackendProbe {
	readonly state: BackendState;
	start(): Promise<void>;
	retry(): Promise<void>;
	stop(): void;
}

export function createBackendProbe(options: BackendProbeOptions): BackendProbe {
	const url = options.url;
	const timeoutMs = options.timeoutMs ?? 3000;
	const pollIntervalMs = options.pollIntervalMs ?? 5000;

	let stateValue = $state<BackendState>('loading');
	let controller: AbortController | null = null;
	let interval: ReturnType<typeof setInterval> | null = null;
	let stopped = false;

	async function probe(): Promise<void> {
		if (controller) controller.abort();
		const ctrl = new AbortController();
		controller = ctrl;
		const timer = setTimeout(() => ctrl.abort(), timeoutMs);
		try {
			const res = await fetch(url, { signal: ctrl.signal });
			if (stopped) return;
			stateValue = res.ok ? 'ready' : 'offline';
		} catch {
			if (!stopped) stateValue = 'offline';
		} finally {
			clearTimeout(timer);
			if (controller === ctrl) controller = null;
		}
		startPollingIfOffline();
	}

	function startPollingIfOffline(): void {
		if (stopped) return;
		if (stateValue === 'offline' && interval === null) {
			interval = setInterval(() => {
				void probe();
			}, pollIntervalMs);
		}
		if (stateValue === 'ready' && interval !== null) {
			clearInterval(interval);
			interval = null;
		}
	}

	return {
		get state() {
			return stateValue;
		},
		async start() {
			stopped = false;
			await probe();
		},
		async retry() {
			stopped = false;
			await probe();
		},
		stop() {
			stopped = true;
			if (interval !== null) {
				clearInterval(interval);
				interval = null;
			}
			if (controller) {
				controller.abort();
				controller = null;
			}
		}
	};
}
