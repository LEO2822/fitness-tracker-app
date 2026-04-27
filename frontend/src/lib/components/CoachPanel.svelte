<script lang="ts">
	import { tick } from 'svelte';
	import CoachMessage from '$lib/components/CoachMessage.svelte';
	import {
		DISCLAIMER,
		askCoachStream,
		createConversation,
		fetchConversationMessages,
		listConversations,
		type ConversationSummary,
		type CoachOutput
	} from '$lib/coach';
	import { GOALS, last14Days } from '$lib/data';
	import { store } from '$lib/store.svelte';
	import type { ChatMsg } from '$lib/types';

	let history = $state<ChatMsg[]>([]);
	let chips = $state<string[]>([
		"How's my week looking?",
		'What should I do tomorrow?',
		'Am I overdoing it?'
	]);
	let pending = $state(false);
	let draft = $state('');
	let scroller: HTMLDivElement | null = $state(null);
	let currentController: AbortController | null = null;

	let historyOpen = $state(false);
	let conversations = $state<ConversationSummary[]>([]);
	let conversationsLoading = $state(false);
	let conversationsError = $state<string | null>(null);

	const profile = $derived(store.state.profile);
	const activities = $derived(store.state.activities);
	const goalLabel = $derived(
		(GOALS.find((g) => g.id === profile?.goal)?.label ?? '—').toUpperCase()
	);
	const sessionCount = $derived(last14Days(activities).length);
	const conversationId = $derived(store.state.currentConversationId);

	$effect(() => {
		const id = conversationId;
		if (!id) {
			history = [];
			return;
		}
		let cancelled = false;
		(async () => {
			try {
				const msgs = await fetchConversationMessages(id);
				if (cancelled) return;
				history = msgs.map((m) => ({ role: m.role, content: m.content }));
			} catch {
				if (!cancelled) history = [];
			}
		})();
		return () => {
			cancelled = true;
		};
	});

	$effect(() => {
		return () => {
			if (currentController) {
				currentController.abort();
				currentController = null;
			}
		};
	});

	async function ensureConversation(): Promise<string | null> {
		if (store.state.currentConversationId) return store.state.currentConversationId;
		try {
			const created = await createConversation(null);
			store.setCurrentConversationId(created.id);
			conversations = [created, ...conversations.filter((c) => c.id !== created.id)];
			return created.id;
		} catch {
			return null;
		}
	}

	async function startNewConversation() {
		if (currentController) currentController.abort();
		store.setCurrentConversationId(null);
		history = [];
		historyOpen = false;
		try {
			const created = await createConversation(null);
			store.setCurrentConversationId(created.id);
			conversations = [created, ...conversations.filter((c) => c.id !== created.id)];
		} catch {
			/* fall back to lazy create on first send */
		}
	}

	async function toggleHistory() {
		historyOpen = !historyOpen;
		if (historyOpen && conversations.length === 0) {
			await refreshConversations();
		}
	}

	async function refreshConversations() {
		conversationsLoading = true;
		conversationsError = null;
		try {
			conversations = await listConversations({ limit: 50 });
		} catch {
			conversationsError = 'Could not load history.';
		} finally {
			conversationsLoading = false;
		}
	}

	async function selectConversation(id: string) {
		if (currentController) currentController.abort();
		store.setCurrentConversationId(id);
		historyOpen = false;
	}

	function conversationLabel(c: ConversationSummary): string {
		if (c.title && c.title.trim()) return c.title;
		return 'New conversation';
	}

	async function send(text?: string) {
		const t = (text ?? draft).trim();
		if (!t || pending || !profile) return;
		draft = '';
		pending = true;
		if (currentController) currentController.abort();
		const controller = new AbortController();
		currentController = controller;
		const cid = await ensureConversation();
		const priorHistory = history;
		const userMsg: ChatMsg = { role: 'user', content: t };
		history = [...history, userMsg, { role: 'coach', content: '' }];
		await tick();
		scrollToBottom();

		try {
			for await (const event of askCoachStream(
				{
					profile,
					activities,
					history: priorHistory,
					userMessage: t,
					...(cid ? { conversationId: cid } : {})
				},
				{ signal: controller.signal }
			)) {
				if (event.type === 'error') throw new Error(event.message);
				if (event.type === 'text' && event.delta) {
					appendCoachText(event.delta);
					await tick();
					scrollToBottom();
				} else if (event.output) {
					applyCoachOutput(event.output);
					await tick();
					scrollToBottom();
				}
			}
			void refreshConversations();
		} catch (error) {
			if (controller.signal.aborted) return;
			const message =
				error instanceof Error && error.message ? error.message : 'Try again in a moment.';
			history = [
				...history.slice(0, -1),
				{
					role: 'coach',
					content: `I couldn't reach the model just now. ${message}\n\n${DISCLAIMER}`,
					error: true
				}
			];
		} finally {
			if (currentController === controller) currentController = null;
			pending = false;
			await tick();
			scrollToBottom();
		}
	}

	function appendCoachText(delta: string) {
		const idx = history.length - 1;
		if (idx < 0) return;
		const last = history[idx];
		if (last.role !== 'coach') return;
		const next = { ...last, content: (last.content ?? '') + delta };
		history = [...history.slice(0, idx), next];
	}

	function applyCoachOutput(output: CoachOutput) {
		const idx = history.length - 1;
		if (idx < 0) return;
		const last = history[idx];
		const replyContent = last.role === 'coach' && last.content ? last.content : output.reply;
		history = [
			...history.slice(0, idx),
			{
				role: 'coach',
				content: replyContent,
				plan: output.plan,
				replaced: !output.safety.safe
			}
		];
		if (output.chips.length) chips = output.chips;
	}

	function scrollToBottom() {
		if (scroller) scroller.scrollTop = scroller.scrollHeight;
	}

	function onSubmit(e: SubmitEvent) {
		e.preventDefault();
		send();
	}
</script>

<aside class="coach-panel">
	<div class="coach-panel-head">
		<div class="coach-panel-row">
			<div class="meta">AI COACH</div>
			<div class="coach-panel-actions">
				<button
					type="button"
					class="ghost-icon"
					title="Start a new chat"
					aria-label="Start a new chat"
					disabled={pending}
					onclick={startNewConversation}
				>
					+
				</button>
				<button
					type="button"
					class="ghost-icon"
					title="Browse history"
					aria-label="Browse history"
					aria-pressed={historyOpen}
					onclick={toggleHistory}
				>
					⌖
				</button>
			</div>
		</div>
		<h2 class="coach-panel-title">Coach.</h2>
		<div class="kv coach-panel-kv">
			<div>LVL <b>{profile?.level ?? '—'}</b></div>
			<div>GOAL <b>{goalLabel}</b></div>
			<div>14D <b>{sessionCount}</b></div>
		</div>
	</div>

	{#if historyOpen}
		<div class="coach-history-panel">
			<div class="coach-history-head">
				<span class="mono upper dim" style="font-size: 11px; letter-spacing: 1px">History</span>
				<button class="btn-link" type="button" onclick={refreshConversations}>Refresh</button>
			</div>
			{#if conversationsLoading}
				<div class="muted">Loading…</div>
			{:else if conversationsError}
				<div class="muted">{conversationsError}</div>
			{:else if conversations.length === 0}
				<div class="muted">No past conversations yet.</div>
			{:else}
				<ul class="coach-history-list">
					{#each conversations as c (c.id)}
						<li>
							<button
								type="button"
								class={['coach-history-item', c.id === conversationId ? 'active' : '']}
								onclick={() => selectConversation(c.id)}
							>
								{conversationLabel(c)}
							</button>
						</li>
					{/each}
				</ul>
			{/if}
		</div>
	{/if}

	<div bind:this={scroller} class="chat coach-panel-chat">
		{#if history.length === 0 && !pending}
			<div class="msg coach">
				<div class="who">Coach</div>
				<div class="body">
					<p>Ready when you are. Tap a question below or type your own.</p>
				</div>
			</div>
		{/if}
		{#each history as m, i (i)}
			<div class={['msg', m.role]}>
				<div class="who">
					{m.role === 'user' ? 'You' : 'Coach'}{m.replaced ? ' · safety fallback' : ''}
				</div>
				<div class="body">
					{#if m.role === 'coach'}
						{#if m.content}
							<CoachMessage md={m.content} />
							{#if m.plan}
								<div class="coach-plan">
									<div>
										<div class="coach-plan-label">Focus</div>
										<p>{m.plan.focus}</p>
									</div>
									<div>
										<div class="coach-plan-label">Next</div>
										<ul>
											{#each m.plan.next_steps as step (step)}
												<li>{step}</li>
											{/each}
										</ul>
									</div>
									{#if m.plan.cautions.length}
										<div>
											<div class="coach-plan-label">Caution</div>
											<ul>
												{#each m.plan.cautions as caution (caution)}
													<li>{caution}</li>
												{/each}
											</ul>
										</div>
									{/if}
								</div>
							{/if}
						{:else}
							<p class="dim mono upper" style="font-size: 12px; letter-spacing: 1px">
								<span class="spin"></span> &nbsp; Thinking
							</p>
						{/if}
					{:else}
						<p>{m.content}</p>
					{/if}
				</div>
			</div>
		{/each}
	</div>

	{#if chips.length > 0}
		<div class="coach-panel-chips">
			<div class="mono upper dim" style="font-size: 11px; letter-spacing: 1px; margin-bottom: 8px">
				Suggested
			</div>
			<div class="chips">
				{#each chips as c, i (i)}
					<button class="chip" disabled={pending} onclick={() => send(c)}>{c}</button>
				{/each}
			</div>
		</div>
	{/if}

	<form onsubmit={onSubmit} class="coach-panel-composer">
		<input
			type="text"
			placeholder={profile ? 'Ask Coach…' : 'Set up profile first.'}
			bind:value={draft}
			disabled={pending || !profile}
		/>
		<button type="submit" aria-label="Send message" disabled={pending || !profile || !draft.trim()}>
			<span aria-hidden="true">→</span>
		</button>
	</form>
</aside>

<style>
	.coach-panel-row {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 8px;
	}
	.coach-panel-actions {
		display: flex;
		gap: 4px;
	}
	.ghost-icon {
		width: 26px;
		height: 26px;
		border-radius: 6px;
		border: 1px solid var(--fg-15, rgba(255, 255, 255, 0.1));
		background: transparent;
		color: inherit;
		display: inline-flex;
		align-items: center;
		justify-content: center;
		font-size: 14px;
		line-height: 1;
		cursor: pointer;
		opacity: 0.6;
		transition:
			opacity 0.15s ease,
			border-color 0.15s ease;
	}
	.ghost-icon:hover:not(:disabled) {
		opacity: 1;
		border-color: var(--fg-50, rgba(255, 255, 255, 0.4));
	}
	.ghost-icon[aria-pressed='true'] {
		opacity: 1;
	}
	.ghost-icon:disabled {
		cursor: not-allowed;
		opacity: 0.3;
	}
	.coach-history-panel {
		border-top: 1px solid var(--fg-15, rgba(255, 255, 255, 0.1));
		border-bottom: 1px solid var(--fg-15, rgba(255, 255, 255, 0.1));
		padding: 10px 16px;
		max-height: 220px;
		overflow: auto;
	}
	.coach-history-head {
		display: flex;
		align-items: center;
		justify-content: space-between;
		margin-bottom: 8px;
	}
	.coach-history-list {
		list-style: none;
		padding: 0;
		margin: 0;
		display: flex;
		flex-direction: column;
		gap: 2px;
	}
	.coach-history-item {
		width: 100%;
		text-align: left;
		background: transparent;
		border: 0;
		padding: 6px 8px;
		font-size: 12px;
		color: inherit;
		cursor: pointer;
		border-radius: 4px;
		opacity: 0.75;
	}
	.coach-history-item:hover {
		opacity: 1;
		background: var(--fg-05, rgba(255, 255, 255, 0.05));
	}
	.coach-history-item.active {
		opacity: 1;
		background: var(--fg-10, rgba(255, 255, 255, 0.08));
	}
</style>
