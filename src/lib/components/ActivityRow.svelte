<script lang="ts">
	import type { Snippet } from 'svelte';
	import { TYPE_LABEL, fmtRel } from '$lib/data';
	import type { Activity } from '$lib/types';
	import IntensityDots from './IntensityDots.svelte';

	interface Props {
		activity: Activity;
		showWeekday?: boolean;
		actions?: Snippet;
	}
	let { activity, showWeekday = false, actions }: Props = $props();

	const weekday = $derived(
		new Date(activity.date).toLocaleDateString(undefined, { weekday: 'short' }).toUpperCase()
	);
</script>

<div class="row">
	<div class="when">{fmtRel(activity.date)}</div>
	<div class="what">
		<div class="title">{TYPE_LABEL[activity.type]} — {activity.duration} min</div>
		<div class="desc">{activity.description}</div>
		<div class="meta">
			<span><IntensityDots value={activity.intensity} /> &nbsp; INT {activity.intensity}/5</span>
			<span>FELT {activity.feeling.toUpperCase()}</span>
			{#if showWeekday}
				<span>{weekday}</span>
			{/if}
		</div>
	</div>
	<div class="actions">
		{#if actions}{@render actions()}{/if}
	</div>
</div>
