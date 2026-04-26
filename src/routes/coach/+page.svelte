<script lang="ts">
	import { tick } from 'svelte';
	import CoachMessage from '$lib/components/CoachMessage.svelte';
	import { DISCLAIMER, askCoach } from '$lib/coach';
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

	const profile = $derived(store.state.profile);
	const activities = $derived(store.state.activities);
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
		history = [...history, userMsg];
		await tick();
		scrollToBottom();

		try {
			const result = await askCoach({
				profile,
				activities,
				history,
				userMessage: t
			});
			history = [...history, { role: 'coach', content: result.reply, replaced: result.replaced }];
			if (result.chips.length) chips = result.chips;
		} catch {
			history = [
				...history,
				{
					role: 'coach',
					content: `I couldn't reach the model just now. Try again in a moment.\n\n${DISCLAIMER}`,
					error: true
				}
			];
		} finally {
			pending = false;
			await tick();
			scrollToBottom();
		}
	}

	function scrollToBottom() {
		if (scroller) scroller.scrollTop = scroller.scrollHeight;
	}

	function onSubmit(e: SubmitEvent) {
		e.preventDefault();
		send();
	}
</script>

<div class="stack-lg">
	<div class="page-head">
		<div>
			<div class="meta">AI COACH</div>
			<h1 class="display">Coach.</h1>
			<div class="muted" style="margin-top: 12px; max-width: 560px">
				Specific, grounded advice based on your last 14 days. Not a doctor — never has been, never
				will be.
			</div>
		</div>
		<div class="kv">
			<div>LEVEL <b>{profile?.level ?? '—'}</b></div>
			<div>GOAL <b>{goalLabel}</b></div>
			<div>14D <b>{sessionCount} SESS</b></div>
		</div>
	</div>

	<div bind:this={scroller} class="chat" style="min-height: 320px">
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
						<CoachMessage md={m.content} />
					{:else}
						<p>{m.content}</p>
					{/if}
				</div>
			</div>
		{/each}
		{#if pending}
			<div class="msg coach">
				<div class="who">Coach</div>
				<div class="body">
					<p class="dim mono upper" style="font-size: 12px; letter-spacing: 1px">
						<span class="spin"></span> &nbsp; Thinking
					</p>
				</div>
			</div>
		{/if}
	</div>

	{#if chips.length > 0}
		<div>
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

	<form onsubmit={onSubmit} class="composer">
		<input
			type="text"
			placeholder={profile ? 'Ask Coach anything…' : 'Set up your profile first.'}
			bind:value={draft}
			disabled={pending || !profile}
		/>
		<button type="submit" disabled={pending || !profile || !draft.trim()}>Send</button>
	</form>
</div>
