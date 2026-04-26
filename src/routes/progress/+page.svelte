<script lang="ts">
	import ActivityRow from '$lib/components/ActivityRow.svelte';
	import Stat from '$lib/components/Stat.svelte';
	import {
		ACTIVITY_TYPES,
		asciiBars,
		asciiHeatmap,
		asciiWeek,
		last14Days,
		streak,
		thisWeekStats
	} from '$lib/data';
	import { store } from '$lib/store.svelte';

	const activities = $derived(store.state.activities);
	const wk = $derived(thisWeekStats(activities));
	const stk = $derived(streak(activities));
	const recent = $derived(last14Days(activities));

	const byType = $derived(
		ACTIVITY_TYPES.map((t) => ({ label: t.label, value: wk.byType[t.id] || 0 }))
			.filter((i) => i.value > 0)
			.sort((a, b) => b.value - a.value)
	);

	const all = $derived(
		[...activities].sort((a, b) => new Date(b.date).getTime() - new Date(a.date).getTime())
	);

	const week = $derived(asciiWeek(activities));
	const heat = $derived(asciiHeatmap(activities));
	const bars = $derived(asciiBars({ items: byType, width: 32 }));
</script>

<div class="stack-lg">
	<div class="page-head">
		<div>
			<div class="meta">PROGRESS</div>
			<h1 class="display">Numbers.</h1>
			<div class="muted" style="margin-top: 12px; max-width: 520px">
				Consistency is the metric. Intensity is the lever.
			</div>
		</div>
	</div>

	<div class="grid-4 grid">
		<Stat k="Sessions / wk" value={wk.sessions} sub="this week" />
		<Stat k="Minutes / wk" value={wk.minutes} unit="m" sub="this week" />
		<Stat k="Streak" value={stk} unit="d" sub="consecutive" />
		<Stat
			k="14d total"
			value={recent.reduce((s, a) => s + a.duration, 0)}
			unit="m"
			sub={`${recent.length} sessions`}
		/>
	</div>

	<div>
		<h2 class="section">Week shape</h2>
		<h3 class="sub">Minutes per day · current week</h3>
		<div class="card">
			<pre class="ascii">{week}</pre>
		</div>
	</div>

	<div>
		<h2 class="section">14-day intensity</h2>
		<h3 class="sub">Peak intensity per day · · ░ ▒ ▓ █</h3>
		<div class="card">
			<pre class="ascii">{heat}</pre>
		</div>
	</div>

	<div>
		<h2 class="section">By type</h2>
		<h3 class="sub">Minutes this week · {wk.minutes} total</h3>
		<div class="card">
			{#if byType.length === 0}
				<div class="muted">No sessions logged this week.</div>
			{:else}
				<pre class="ascii">{bars}</pre>
			{/if}
		</div>
	</div>

	<div>
		<h2 class="section">All sessions</h2>
		<h3 class="sub">{all.length} total · most recent first</h3>
		<div class="card card-flush" style="padding: 0 24px">
			{#if all.length === 0}
				<div style="padding: 32px 0; color: var(--fg-50)">Nothing logged yet.</div>
			{/if}
			{#each all as a (a.id)}
				<ActivityRow activity={a} />
			{/each}
		</div>
	</div>
</div>
