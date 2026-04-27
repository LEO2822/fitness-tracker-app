import { browser } from '$app/environment';
import { defaultState, makeSeedActivities, SEED_PROFILE, STORE_KEY, ymd } from './data';
import type { Activity, AppState, Profile } from './types';

function loadState(): AppState | null {
	if (!browser) return null;
	try {
		const raw = localStorage.getItem(STORE_KEY);
		if (raw) {
			const parsed = JSON.parse(raw) as Partial<AppState>;
			return { ...defaultState(), ...parsed } as AppState;
		}
	} catch {
		/* noop */
	}
	return null;
}

function persist(state: AppState) {
	if (!browser) return;
	try {
		localStorage.setItem(STORE_KEY, JSON.stringify(state));
	} catch {
		/* noop */
	}
}

class CoachStore {
	state = $state<AppState>(defaultState());

	constructor() {
		if (browser) {
			const loaded = loadState();
			if (loaded) this.state = loaded;
			$effect.root(() => {
				$effect(() => {
					persist(this.state);
				});
			});
		}
	}

	acceptEthics() {
		this.state.onboarded = true;
	}

	setProfile(p: Profile) {
		this.state.profile = p;
	}

	setCurrentConversationId(id: string | null) {
		this.state.currentConversationId = id;
	}

	addActivity(a: Omit<Activity, 'id'> & { id?: string }) {
		const id = a.id ?? `a-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
		this.state.activities = [{ ...a, id }, ...this.state.activities];
	}

	updateActivity(id: string, patch: Partial<Activity>) {
		this.state.activities = this.state.activities.map((a) =>
			a.id === id ? { ...a, ...patch } : a
		);
	}

	deleteActivity(id: string) {
		this.state.activities = this.state.activities.filter((a) => a.id !== id);
	}

	loadDemo() {
		this.state.profile = this.state.profile ?? { ...SEED_PROFILE };
		this.state.activities = makeSeedActivities();
		this.state.seeded = true;
	}

	wipeAll() {
		this.state = defaultState();
		if (browser) {
			try {
				localStorage.removeItem(STORE_KEY);
			} catch {
				/* noop */
			}
		}
	}

	exportData() {
		if (!browser) return;
		const blob = new Blob([JSON.stringify(this.state, null, 2)], {
			type: 'application/json'
		});
		const url = URL.createObjectURL(blob);
		try {
			const a = document.createElement('a');
			a.href = url;
			a.download = `coach-export-${ymd(new Date())}.json`;
			document.body.appendChild(a);
			a.click();
			a.remove();
		} finally {
			URL.revokeObjectURL(url);
		}
	}
}

export const store = new CoachStore();
