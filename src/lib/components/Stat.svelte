<script lang="ts">
	interface Props {
		k: string;
		value: string | number;
		unit?: string;
		sub?: string;
	}
	let { k, value, unit, sub }: Props = $props();
</script>

<div class="stat">
	<div class="k">{k}</div>
	<div class="v">
		{value}{#if unit}<small>{unit}</small>{/if}
	</div>
	{#if sub}
		<div class="sub">{sub}</div>
	{/if}
</div>
