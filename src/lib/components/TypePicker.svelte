<script lang="ts">
	import { ACTIVITY_TYPES } from '$lib/data';
	import type { ActivityType } from '$lib/types';

	interface Props {
		value: ActivityType;
		onchange: (v: ActivityType) => void;
	}
	let { value, onchange }: Props = $props();
</script>

<div class="pills">
	{#each ACTIVITY_TYPES as t (t.id)}
		<button type="button" class="pill" class:on={value === t.id} onclick={() => onchange(t.id)}>
			{t.label}
		</button>
	{/each}
</div>
