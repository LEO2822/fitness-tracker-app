<script lang="ts">
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import ActivityRow from '$lib/components/ActivityRow.svelte';
	import Stat from '$lib/components/Stat.svelte';
	import {
		ACTIVITY_TYPES,
		asciiWeek,
		fmtShort,
		last14Days,
		shouldShowRecoveryBanner,
		streak,
		thisWeekStats
	} from '$lib/data';
	import { store } from '$lib/store.svelte';

	const activities = $derived(store.state.activities);
	const wk = $derived(thisWeekStats(activities));
	const stk = $derived(streak(activities));
	const recent = $derived(last14Days(activities));
	const showRecovery = $derived(shouldShowRecoveryBanner(activities));

	const byTypeItems = $derived(
		ACTIVITY_TYPES.map((t) => ({ label: t.label, value: wk.byType[t.id] || 0 }))
			.filter((i) => i.value > 0)
			.sort((a, b) => b.value - a.value)
	);

	const heroName = $derived(store.state.profile?.name ?? 'Athlete');
	const weekStrip = $derived(asciiWeek(activities));
	const weekNum = $derived(
		String(
			Math.ceil(
				(new Date().getTime() - new Date(new Date().getFullYear(), 0, 1).getTime()) / (7 * 86400000)
			)
		).padStart(2, '0')
	);

	const summary = $derived(
		wk.sessions === 0
			? 'No sessions this week yet. Log one to get started.'
			: `${wk.sessions} session${wk.sessions === 1 ? '' : 's'} this week, ${wk.minutes} minutes total. ${stk > 1 ? `Streak at ${stk} days.` : 'Build the streak by logging today.'}`
	);
</script>

<div class="stack-lg">
	{#if showRecovery}
		<div class="banner warn">
			<div class="ico">Rest</div>
			<div>
				<div class="mono upper" style="font-size: 13px; margin-bottom: 6px">Recovery suggested</div>
				<div class="muted">
					You've logged a max-intensity session every day for 7 days running. Take an easy day or
					full rest before pushing again — sustained 5/5 efforts compound into injury.
				</div>
			</div>
		</div>
	{/if}

	<div class="page-head">
		<div>
			<div class="meta">{fmtShort(new Date()).replace(',', '')} · WEEK {weekNum}</div>
			<h1 class="display">Hi, {heroName}.</h1>
			<div class="muted" style="max-width: 560px; margin-top: 12px">
				{summary}
			</div>
		</div>
		<div style="display: flex; gap: 8px">
			<button class="btn btn-primary" onclick={() => goto(resolve('/log'))}>+ Log Session</button>
			<button class="btn btn-ghost" onclick={() => goto(resolve('/coach'))}>Ask Coach</button>
		</div>
	</div>

	<div class="grid-4 grid">
		<Stat
			k="Sessions / wk"
			value={wk.sessions}
			sub={`${store.state.profile?.weeklyHours ?? 0}h target`}
		/>
		<Stat
			k="Minutes / wk"
			value={wk.minutes}
			unit="min"
			sub={byTypeItems[0] ? `Top: ${byTypeItems[0].label}` : '—'}
		/>
		<Stat k="Streak" value={stk} unit="d" sub={stk >= 3 ? 'Keep it' : 'Build it'} />
		<Stat
			k="Last 14d total"
			value={recent.length}
			unit="sess"
			sub={`${recent.reduce((s, a) => s + a.duration, 0)} min`}
		/>
	</div>

	<div>
		<h2 class="section">This week</h2>
		<h3 class="sub">Minutes per day · Mon → Sun</h3>
		<div class="card">
			<pre class="ascii">{weekStrip}</pre>
		</div>
	</div>

	<div>
		<h2 class="section">Recent activity</h2>
		<h3 class="sub">Last 14 days · {recent.length} entries</h3>
		<div class="card card-flush" style="padding: 0 24px">
			{#if recent.length === 0}
				<div style="padding: 32px 0; color: var(--fg-50)">Nothing logged yet.</div>
			{/if}
			{#each recent.slice(0, 6) as a (a.id)}
				<ActivityRow activity={a}>
					{#snippet actions()}
						<button class="btn-link" onclick={() => goto(resolve('/log'))}>EDIT</button>
					{/snippet}
				</ActivityRow>
			{/each}
		</div>
		{#if recent.length > 6}
			<div style="margin-top: 16px">
				<button class="btn btn-ghost" onclick={() => goto(resolve('/progress'))}
					>See All Progress</button
				>
			</div>
		{/if}
	</div>
</div>
