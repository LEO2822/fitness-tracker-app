<script lang="ts">
	import { untrack } from 'svelte';
	import { FITNESS_LEVELS, GOALS, checkGoalText } from '$lib/data';
	import type { FitnessLevel, Goal, Profile } from '$lib/types';

	interface Props {
		initial?: Profile | null;
		onsave: (p: Profile) => void | Promise<void>;
		oncancel?: (() => void) | null;
	}

	let { initial = null, onsave, oncancel = null }: Props = $props();

	const seed = untrack(() => initial);

	let name = $state(seed?.name ?? '');
	let age = $state<string>(seed?.age != null ? String(seed.age) : '');
	let level = $state<FitnessLevel>(seed?.level ?? 'beginner');
	let goal = $state<Goal>(seed?.goal ?? 'stay_active');
	let goalDetail = $state(seed?.goalDetail ?? '');
	let weeklyHours = $state<string>(seed?.weeklyHours != null ? String(seed.weeklyHours) : '3');
	let errors = $state<string[]>([]);
	let saving = $state(false);

	async function submit(e: SubmitEvent) {
		e.preventDefault();
		const errs: string[] = [];
		if (!name.trim()) errs.push('Name is required.');
		const ageN = parseInt(age, 10);
		if (!ageN || ageN < 13 || ageN > 100) errs.push('Age should be between 13 and 100.');
		const wh = parseFloat(weeklyHours);
		if (isNaN(wh) || wh < 0.5 || wh > 40) errs.push('Weekly hours should be 0.5–40.');
		errs.push(...checkGoalText(goalDetail));

		if (errs.length) {
			errors = errs;
			return;
		}
		errors = [];
		saving = true;
		try {
			await onsave({
				name: name.trim(),
				age: ageN,
				level,
				goal,
				goalDetail: goalDetail.trim(),
				weeklyHours: wh
			});
		} catch (error) {
			errors = [
				error instanceof Error && error.message
					? error.message
					: 'Profile could not be saved. Check that the backend is running.'
			];
		} finally {
			saving = false;
		}
	}
</script>

<form onsubmit={submit} class="stack-lg" style="max-width: 640px">
	<div class="grid-3 grid" style="grid-template-columns: 1fr 1fr 1fr">
		<label class="field">
			<span class="lab">Name</span>
			<input type="text" bind:value={name} placeholder="Alex" disabled={saving} />
		</label>
		<label class="field">
			<span class="lab">Age</span>
			<input type="number" min="13" max="100" bind:value={age} placeholder="31" disabled={saving} />
		</label>
		<label class="field">
			<span class="lab">Hrs / Week</span>
			<input
				type="number"
				min="0.5"
				max="40"
				step="0.5"
				bind:value={weeklyHours}
				disabled={saving}
			/>
		</label>
	</div>

	<div>
		<span
			class="lab mono upper"
			style="font-size: 13px; color: var(--fg-70); display: block; margin-bottom: 8px"
		>
			Fitness level
		</span>
		<div class="pills">
			{#each FITNESS_LEVELS as l (l.id)}
				<button
					type="button"
					class="pill"
					class:on={level === l.id}
					disabled={saving}
					onclick={() => (level = l.id)}
				>
					{l.label}
				</button>
			{/each}
		</div>
	</div>

	<div>
		<span
			class="lab mono upper"
			style="font-size: 13px; color: var(--fg-70); display: block; margin-bottom: 8px"
		>
			Primary goal
		</span>
		<div class="pills">
			{#each GOALS as g (g.id)}
				<button
					type="button"
					class="pill"
					class:on={goal === g.id}
					disabled={saving}
					onclick={() => (goal = g.id)}
				>
					{g.label}
				</button>
			{/each}
		</div>
	</div>

	<label class="field">
		<span class="lab">Goal in your own words (optional)</span>
		<textarea
			bind:value={goalDetail}
			disabled={saving}
			placeholder="e.g. Run a half-marathon by spring without losing my Tuesday strength session."
		></textarea>
	</label>

	{#if errors.length > 0}
		<div class="banner warn">
			<div class="ico">Blocked</div>
			<div>
				<div class="mono upper" style="font-size: 12px; margin-bottom: 6px">Profile not saved</div>
				<ul style="margin: 0; padding-left: 18px">
					{#each errors as e (e)}
						<li style="margin-bottom: 4px">{e}</li>
					{/each}
				</ul>
			</div>
		</div>
	{/if}

	<div style="display: flex; gap: 8px">
		<button type="submit" class="btn btn-primary" disabled={saving}>
			{saving ? 'Saving...' : 'Save Profile'}
		</button>
		{#if oncancel}
			<button type="button" class="btn btn-ghost" onclick={oncancel}>Cancel</button>
		{/if}
	</div>
</form>
