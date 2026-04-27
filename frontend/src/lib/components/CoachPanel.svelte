<script lang="ts">
	import { tick } from 'svelte';
	import CoachMessage from '$lib/components/CoachMessage.svelte';
	import { DISCLAIMER, askCoachStream, type CoachOutput } from '$lib/coach';
	import { GOALS, last14Days } from '$lib/data';
	import { store } from '$lib/store.svelte';
	import type { ChatMsg } from '$lib/types';

	let chips = $state<string[]>([
		"How's my week looking?",
		'What should I do tomorrow?',
		'Am I overdoing it?'
	]);
	let pending = $state(false);
	let draft = $state('');
	let historyOpen = $state(false);
	let scroller: HTMLDivElement | null = $state(null);

	const profile = $derived(store.state.profile);
	const activities = $derived(store.state.activities);
	const history = $derived(store.coachHistory);
	const conversations = $derived(store.coachConversations);
	const activeConversation = $derived(
		conversations.find((conversation) => conversation.id === store.activeConversationId)
	);
	const goalLabel = $derived(
		(GOALS.find((g) => g.id === profile?.goal)?.label ?? '—').toUpperCase()
	);
	const sessionCount = $derived(last14Days(activities).length);

	async function send(text?: string) {
		const t = (text ?? draft).trim();
		if (!t || pending || !profile) return;
		draft = '';
		pending = true;
		const userMsg: ChatMsg = { role: 'user', content: t };
		store.coachHistory = [...history, userMsg, { role: 'coach', content: '' }];
		await tick();
		scrollToBottom();

		try {
			for await (const event of askCoachStream(t, store.activeConversationId)) {
				if (event.type === 'error') throw new Error(event.message);
				if (event.output) {
					applyCoachOutput(event.output);
					await tick();
					scrollToBottom();
				}
			}
			await store.refreshCoachHistory();
			await store.refreshCoachConversations();
		} catch (error) {
			const message =
				error instanceof Error && error.message ? error.message : 'Try again in a moment.';
			store.coachHistory = [
				...store.coachHistory.slice(0, -1),
				{
					role: 'coach',
					content: `I couldn't reach the model just now. ${message}\n\n${DISCLAIMER}`,
					error: true
				}
			];
		} finally {
			pending = false;
			await tick();
			scrollToBottom();
		}
	}

	function applyCoachOutput(output: CoachOutput) {
		store.coachHistory = [
			...store.coachHistory.slice(0, -1),
			{
				role: 'coach',
				content: output.reply,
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

	async function newChat() {
		if (pending) return;
		historyOpen = false;
		await store.startNewCoachChat();
	}

	async function selectConversation(conversationId: string) {
		if (pending) return;
		historyOpen = false;
		await store.selectCoachConversation(conversationId);
		await tick();
		scrollToBottom();
	}
</script>

<aside class="coach-panel">
	<div class="coach-panel-head">
		<div class="coach-panel-toolbar">
			<div>
				<div class="meta">AI COACH</div>
				{#if activeConversation}
					<div class="coach-panel-context">{activeConversation.title}</div>
				{/if}
			</div>
			<div class="coach-panel-actions">
				<button
					type="button"
					class="icon-btn"
					aria-label="New chat"
					disabled={pending}
					onclick={newChat}
				>
					+
				</button>
				<button
					type="button"
					class="icon-btn"
					aria-label="Open chat history"
					aria-expanded={historyOpen}
					disabled={pending || conversations.length === 0}
					onclick={() => (historyOpen = !historyOpen)}
				>
					≡
				</button>
			</div>
		</div>
		<h2 class="coach-panel-title">Coach.</h2>
		<div class="kv coach-panel-kv">
			<div>LVL <b>{profile?.level ?? '—'}</b></div>
			<div>GOAL <b>{goalLabel}</b></div>
			<div>14D <b>{sessionCount}</b></div>
		</div>
		{#if historyOpen}
			<div class="coach-history-menu">
				{#each conversations as conversation (conversation.id)}
					<button
						type="button"
						class:active={conversation.id === store.activeConversationId}
						onclick={() => selectConversation(conversation.id)}
					>
						<span>{conversation.title}</span>
						<small>{conversation.messageCount} msgs</small>
					</button>
				{/each}
			</div>
		{/if}
	</div>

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
