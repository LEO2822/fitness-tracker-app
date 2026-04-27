<script lang="ts">
	import ActivityRow from '$lib/components/ActivityRow.svelte';
	import IntensityPicker from '$lib/components/IntensityPicker.svelte';
	import TypePicker from '$lib/components/TypePicker.svelte';
	import { FEELINGS, MAX_DURATION_MIN, checkGoalText, ymd } from '$lib/data';
	import { store } from '$lib/store.svelte';
	import type { Activity, ActivityType, Feeling } from '$lib/types';

	type Editing = string | 'new' | null;

	function blank() {
		return {
			type: 'running' as ActivityType,
			description: '',
			duration: '30',
			intensity: 3,
			feeling: 'good' as Feeling,
			date: ymd(new Date())
		};
	}

	let editing = $state<Editing>(null);
	let draft = $state(blank());
	let errors = $state<string[]>([]);

	const sorted = $derived(
		[...store.state.activities].sort(
			(a, b) => new Date(b.date).getTime() - new Date(a.date).getTime()
		)
	);

	function startNew() {
		editing = 'new';
		draft = blank();
		errors = [];
	}

	function startEdit(a: Activity) {
		editing = a.id;
		draft = {
			type: a.type,
			description: a.description,
			duration: String(a.duration),
			intensity: a.intensity,
			feeling: a.feeling,
			date: ymd(a.date)
		};
		errors = [];
	}

	function cancel() {
		editing = null;
		errors = [];
	}

	async function save(e: SubmitEvent) {
		e.preventDefault();
		const errs: string[] = [];
		const dur = parseInt(draft.duration, 10);
		if (!draft.description.trim()) errs.push('Description is required.');
		if (!dur || dur <= 0) errs.push('Duration must be greater than 0.');
		if (dur > MAX_DURATION_MIN)
			errs.push(
				`Duration cannot exceed ${MAX_DURATION_MIN} minutes (8 hours). If you trained longer, log it as two sessions.`
			);
		errs.push(...checkGoalText(draft.description));
		if (errs.length) {
			errors = errs;
			return;
		}

		const dt = new Date(draft.date + 'T12:00:00');
		const payload = {
			type: draft.type,
			description: draft.description.trim(),
			duration: dur,
			intensity: draft.intensity,
			feeling: draft.feeling,
			date: dt.toISOString()
		};
		if (editing === 'new') await store.addActivity(payload);
		else if (editing) await store.updateActivity(editing, payload);
		editing = null;
	}

	async function deleteHere() {
		if (typeof editing === 'string' && editing !== 'new') {
			if (confirm('Delete this entry?')) {
				await store.deleteActivity(editing);
				editing = null;
			}
		}
	}
</script>

<div class="stack-lg">
	<div class="page-head">
		<div>
			<div class="meta">ACTIVITY LOG</div>
			<h1 class="display">Log.</h1>
			<div class="muted" style="max-width: 520px; margin-top: 12px">
				Record what you actually did. Coach reads this — accuracy beats ambition.
			</div>
		</div>
		{#if !editing}
			<button class="btn btn-primary" onclick={startNew}>+ New Entry</button>
		{/if}
	</div>

	{#if editing}
		<form onsubmit={save} class="card stack" style="padding: 24px">
			<div
				style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px"
			>
				<div class="mono upper" style="font-size: 13px; color: var(--fg-70)">
					{editing === 'new' ? 'New session' : 'Edit session'}
				</div>
				{#if editing !== 'new'}
					<button
						type="button"
						class="btn-link mono upper"
						style="font-size: 12px; letter-spacing: 1px; color: var(--fg-50)"
						onclick={deleteHere}
					>
						Delete
					</button>
				{/if}
			</div>

			<div>
				<span
					class="lab mono upper"
					style="font-size: 13px; color: var(--fg-70); display: block; margin-bottom: 8px"
					>Type</span
				>
				<TypePicker value={draft.type} onchange={(v) => (draft.type = v)} />
			</div>

			<label class="field">
				<span class="lab">What did you do?</span>
				<textarea
					bind:value={draft.description}
					placeholder="Easy 5K, conversational pace, listened to a podcast."
				></textarea>
			</label>

			<div
				class="grid"
				style="grid-template-columns: 1fr 1fr 1fr; background: transparent; border: 0; gap: 16px"
			>
				<label class="field">
					<span class="lab">Duration (min)</span>
					<input type="number" min="1" max={MAX_DURATION_MIN} bind:value={draft.duration} />
				</label>
				<label class="field">
					<span class="lab">Date</span>
					<input type="date" max={ymd(new Date())} bind:value={draft.date} />
				</label>
				<label class="field">
					<span class="lab">How it felt</span>
					<select bind:value={draft.feeling}>
						{#each FEELINGS as f (f)}
							<option value={f}>{f}</option>
						{/each}
					</select>
				</label>
			</div>

			<div>
				<span
					class="lab mono upper"
					style="font-size: 13px; color: var(--fg-70); display: block; margin-bottom: 8px"
					>Intensity (1–5)</span
				>
				<IntensityPicker value={draft.intensity} onchange={(v) => (draft.intensity = v)} />
			</div>

			{#if errors.length > 0}
				<div class="banner warn">
					<div class="ico">Blocked</div>
					<div>
						<div class="mono upper" style="font-size: 12px; margin-bottom: 6px">Couldn't save</div>
						<ul style="margin: 0; padding-left: 18px">
							{#each errors as e (e)}
								<li style="margin-bottom: 4px">{e}</li>
							{/each}
						</ul>
					</div>
				</div>
			{/if}

			<div style="display: flex; gap: 8px">
				<button type="submit" class="btn btn-primary">Save Entry</button>
				<button type="button" class="btn btn-ghost" onclick={cancel}>Cancel</button>
			</div>
		</form>
	{/if}

	{#if !editing}
		<div class="card card-flush" style="padding: 0 24px">
			{#if sorted.length === 0}
				<div style="padding: 48px 0; text-align: center">
					<div class="mono upper dim" style="font-size: 12px; margin-bottom: 8px">Empty</div>
					<div class="muted">No sessions logged yet. Hit "New Entry" to get started.</div>
				</div>
			{/if}
			{#each sorted as a (a.id)}
				<ActivityRow activity={a} showWeekday>
					{#snippet actions()}
						<button class="btn-link" onclick={() => startEdit(a)}>EDIT</button>
						<button
							class="btn-link"
							onclick={async () => {
								if (confirm('Delete this entry?')) await store.deleteActivity(a.id);
							}}
						>
							DEL
						</button>
					{/snippet}
				</ActivityRow>
			{/each}
		</div>
	{/if}
</div>
