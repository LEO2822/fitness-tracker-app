import { browser } from '$app/environment';
import { apiFetch, apiJson } from './api';
import { defaultState, ymd } from './data';
import type { Activity, AppState, ChatMsg, CoachConversation, Profile } from './types';

class CoachStore {
	state = $state<AppState>(defaultState());
	coachHistory = $state<ChatMsg[]>([]);
	coachConversations = $state<CoachConversation[]>([]);
	activeConversationId = $state('default');
	ready = $state(false);
	loading = $state(false);
	error = $state('');

	constructor() {
		if (browser) void this.init();
	}

	async init() {
		if (this.loading || this.ready) return;
		this.loading = true;
		this.error = '';
		try {
			this.state = await apiJson<AppState>('/api/app-state');
			await this.refreshCoachConversations();
			await this.selectCoachConversation(this.coachConversations[0]?.id ?? 'default');
			this.ready = true;
		} catch {
			this.error = 'Backend is unavailable. Start the FastAPI server and refresh.';
		} finally {
			this.loading = false;
		}
	}

	async acceptEthics() {
		this.state = await this.mutate<AppState>('/api/onboarding/accept', { method: 'POST' });
	}

	async logout() {
		this.state = await this.mutate<AppState>('/api/session/logout', { method: 'POST' });
		this.coachHistory = [];
		this.coachConversations = [];
		this.activeConversationId = 'default';
	}

	async setProfile(p: Profile) {
		const profile = await this.mutate<Profile>('/api/profile', {
			method: 'PUT',
			body: JSON.stringify(p)
		});
		this.state = { ...this.state, profile };
	}

	async addActivity(a: Omit<Activity, 'id'>) {
		const created = await this.mutate<Activity>('/api/activities', {
			method: 'POST',
			body: JSON.stringify(a)
		});
		this.state = { ...this.state, activities: [created, ...this.state.activities] };
	}

	async updateActivity(id: string, patch: Partial<Activity>) {
		const updated = await this.mutate<Activity>(`/api/activities/${id}`, {
			method: 'PATCH',
			body: JSON.stringify(patch)
		});
		this.state = {
			...this.state,
			activities: this.state.activities.map((a) => (a.id === id ? updated : a))
		};
	}

	async deleteActivity(id: string) {
		await this.mutate<void>(`/api/activities/${id}`, { method: 'DELETE' });
		this.state = {
			...this.state,
			activities: this.state.activities.filter((a) => a.id !== id)
		};
	}

	async loadDemo() {
		this.state = await this.mutate<AppState>('/api/demo/load', { method: 'POST' });
	}

	async wipeAll() {
		this.state = await this.mutate<AppState>('/api/data', { method: 'DELETE' });
		this.coachHistory = [];
		this.coachConversations = [];
		this.activeConversationId = 'default';
	}

	async refreshCoachHistory(conversationId = this.activeConversationId) {
		this.coachHistory = (
			await this.mutate<ChatMsg[]>(`/api/coach/conversations/${conversationId}`)
		).map((message) => ({
			...message,
			error: false
		}));
	}

	async refreshCoachConversations() {
		this.coachConversations = await this.mutate<CoachConversation[]>('/api/coach/conversations');
	}

	async startNewCoachChat() {
		this.activeConversationId =
			typeof crypto !== 'undefined' && 'randomUUID' in crypto
				? crypto.randomUUID()
				: `chat-${Date.now()}`;
		this.coachHistory = [];
	}

	async selectCoachConversation(conversationId: string) {
		this.activeConversationId = conversationId;
		await this.refreshCoachHistory(conversationId);
	}

	async exportData() {
		if (!browser) return;
		const response = await apiFetch('/api/export');
		const blob = await response.blob();
		const url = URL.createObjectURL(blob);
		const a = document.createElement('a');
		a.href = url;
		a.download = `coach-export-${ymd(new Date())}.json`;
		document.body.appendChild(a);
		a.click();
		a.remove();
		setTimeout(() => URL.revokeObjectURL(url), 1000);
	}

	private async mutate<T>(path: string, init?: RequestInit): Promise<T> {
		this.error = '';
		try {
			if (init?.method === 'DELETE') {
				const response = await apiFetch(path, init);
				if (response.status === 204) return undefined as T;
				return (await response.json()) as T;
			}
			return await apiJson<T>(path, init);
		} catch (error) {
			this.error =
				error instanceof Error && error.message ? error.message : 'Backend request failed.';
			throw error;
		}
	}
}

export const store = new CoachStore();
