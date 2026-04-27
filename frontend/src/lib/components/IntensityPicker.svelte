<script lang="ts">
	interface Props {
		value: number;
		onchange: (v: number) => void;
	}
	let { value, onchange }: Props = $props();
</script>

<div class="pills" role="radiogroup" aria-label="Intensity">
	{#each [1, 2, 3, 4, 5] as i (i)}
		<button
			type="button"
			role="radio"
			aria-checked={value === i}
			class="pill"
			class:on={value === i}
			onclick={() => onchange(i)}
		>
			{i}
		</button>
	{/each}
</div>
