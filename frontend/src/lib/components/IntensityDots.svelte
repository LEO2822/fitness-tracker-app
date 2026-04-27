<script lang="ts">
	interface Props {
		value: number;
	}
	let { value }: Props = $props();
</script>

<span class="dots" aria-label="Intensity {value} of 5">
	{#each [1, 2, 3, 4, 5] as i (i)}
		<span class="d" class:on={i <= value}></span>
	{/each}
</span>
